"""Serveur MCP ResolvIT : quatre outils, jeton vérifié, règles dans core/services."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Annotated, Any, Literal

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.server.auth.providers.jwt import JWTVerifier
from fastmcp.server.dependencies import get_access_token
from pydantic import Field
from sqlalchemy import select

from core.base import SessionLocal
from core.config import MCP_JWT_SECRET
from core.erreurs import ErreurMetier
from core.modeles import Site, Ticket, Utilisateur
from core.services.incidents import (
    incident_en_cours,
    rechercher_incidents,
    signaler_incident,
)
from core.services.parc import lister_equipements, lister_services
from core.services.priorite import evaluer_priorite as evaluer_priorite_service
from core.services.tickets import (
    cloturer_ticket,
    completer_ticket,
    creer_ticket,
    lister_tickets,
    modifier_priorite,
    obtenir_ticket,
    reaffecter_ticket,
    rouvrir_ticket,
)

if len(MCP_JWT_SECRET) < 32:
    raise RuntimeError("MCP_JWT_SECRET doit contenir au moins 32 caractères.")

mcp = FastMCP(
    "resolvit-mcp",
    auth=JWTVerifier(
        public_key=MCP_JWT_SECRET,
        algorithm="HS256",
        issuer="resolvit-backend",
        audience="resolvit-mcp",
    ),
)

ObjetRecherche = Literal["equipement", "service", "incident"]
EtatActif = Literal["operationnel", "degrade", "en_panne", "en_cours", "resolu"]
StatutTicketLit = Literal["ouvert", "en_cours", "resolu", "cloture", "rouvert"]
CategorieLit = Literal[
    "reseau",
    "vpn",
    "messagerie",
    "imprimante",
    "compte",
    "logiciel",
    "materiel",
    "securite",
]
PrioriteLit = Literal["P1", "P2", "P3", "P4"]
OperationLit = Literal[
    "creer",
    "completer",
    "cloturer",
    "rouvrir",
    "signaler_incident",
    "modifier_priorite",
    "reaffecter",
]
NiveauLit = Literal[1, 2, 3]


def _iso(valeur: datetime | None) -> str | None:
    if valeur is None:
        return None
    return valeur.isoformat()


def _site_id(session, site: str | None) -> str | None:
    if not site:
        return None
    trouve = session.get(Site, site)
    if trouve is not None:
        return trouve.id
    trouve = session.scalar(select(Site).where(Site.nom == site))
    if trouve is None:
        raise ErreurMetier("DONNEES_INVALIDES", "Le site indiqué est introuvable.")
    return trouve.id


def _utilisateur_courant(session) -> Utilisateur:
    """Lit l'identifiant dans le jeton, puis recharge le compte en base."""
    jeton = get_access_token()
    if jeton is None:
        raise ErreurMetier("ACCES_REFUSE", "Jeton MCP manquant ou invalide.")
    utilisateur_id = jeton.claims.get("sub")
    if not utilisateur_id:
        raise ErreurMetier("ACCES_REFUSE", "Jeton MCP manquant ou invalide.")
    utilisateur = session.get(Utilisateur, utilisateur_id)
    if utilisateur is None:
        raise ErreurMetier("ACCES_REFUSE", "Jeton MCP manquant ou invalide.")
    return utilisateur


def _executer(action: Callable) -> Any:
    session = SessionLocal()
    try:
        utilisateur = _utilisateur_courant(session)
        return action(session, utilisateur)
    except ErreurMetier as exc:
        raise ToolError(f"{exc.code}: {exc.message}") from exc
    finally:
        session.close()


def _fiche_ticket(ticket: Ticket) -> dict:
    historique = sorted(ticket.historique, key=lambda ligne: ligne.id)
    return {
        "numero": ticket.numero,
        "titre": ticket.titre,
        "priorite": ticket.priorite.value,
        "statut": ticket.statut.value,
        "technicien": ticket.technicien.nom if ticket.technicien else None,
        "echeance": _iso(ticket.echeance),
        "historique": [
            {
                "action": ligne.action,
                "auteur": ligne.auteur.nom if ligne.auteur else ligne.auteur_id,
                "ancien_statut": ligne.ancien_statut,
                "nouveau_statut": ligne.nouveau_statut,
                "commentaire": ligne.commentaire,
                "cree_le": _iso(ligne.cree_le),
            }
            for ligne in historique
        ],
    }


def _resultat_ecriture(ticket: Ticket, message: str) -> dict:
    return {
        "numero": ticket.numero,
        "statut": ticket.statut.value,
        "priorite": ticket.priorite.value,
        "echeance": _iso(ticket.echeance),
        "message": message,
    }


@mcp.tool(annotations={"readOnlyHint": True})
def rechercher_actifs_incidents(
    objet: Annotated[
        ObjetRecherche,
        Field(
            description=(
                "Type d'élément à lister. Valeurs : equipement, service, incident. "
                "Utiliser equipement pour le matériel d'un utilisateur, service pour "
                "l'état d'un service informatique, incident pour une panne globale. "
                "Exemple : equipement."
            )
        ),
    ],
    site: Annotated[
        str | None,
        Field(
            description=(
                "Site à filtrer, identifiant ou nom. Valeurs connues : CAS, RAB, MAR, "
                "Casablanca, Rabat, Marrakech. Omettre pour tous les sites visibles. "
                "Exemple : Casablanca."
            )
        ),
    ] = None,
    etat: Annotated[
        EtatActif | None,
        Field(
            description=(
                "État recherché. Pour un équipement ou un service : operationnel, "
                "degrade, en_panne. Pour un incident : en_cours ou resolu. "
                "Omettre pour ne pas filtrer. Exemple : en_panne."
            )
        ),
    ] = None,
    periode_jours: Annotated[
        int | None,
        Field(
            description=(
                "Nombre de jours en arrière, uniquement pour les incidents. "
                "Entier positif ou zéro. Omettre pour tout l'historique visible. "
                "Exemple : 7."
            ),
            ge=0,
        ),
    ] = None,
    texte: Annotated[
        str | None,
        Field(
            description=(
                "Fragment du nom ou du titre, recherche partielle. "
                "Omettre pour ne pas filtrer. Exemple : VPN."
            )
        ),
    ] = None,
) -> list[dict]:
    """Liste les équipements, services ou incidents visibles par l'appelant.

    À utiliser pour connaître le parc, l'état d'un service ou une panne globale
    avant de créer un ticket. Ne crée ni ne modifie rien. L'identité vient du
    jeton, jamais d'un paramètre.
    """

    def _action(session, utilisateur):
        site_id = _site_id(session, site)
        if objet == "equipement":
            fiches = lister_equipements(
                session, utilisateur, site_id=site_id, etat=etat, texte=texte
            )
            return [
                {
                    "identifiant": fiche.id,
                    "nom": fiche.nom,
                    "etat": fiche.etat.value,
                    "site": fiche.site.nom,
                    "incident_associe": None,
                }
                for fiche in fiches
            ]
        if objet == "service":
            etat_service = etat if etat in ("operationnel", "degrade", "en_panne") else None
            if etat and etat_service is None:
                raise ErreurMetier("DONNEES_INVALIDES", "L'état indiqué n'est pas valide.")
            fiches = lister_services(session, utilisateur, etat=etat_service, texte=texte)
            resultats = []
            for fiche in fiches:
                associe = None
                if site_id:
                    incident = incident_en_cours(session, fiche.id, site_id)
                    associe = incident.id if incident else None
                resultats.append(
                    {
                        "identifiant": fiche.id,
                        "nom": fiche.nom,
                        "etat": fiche.etat.value,
                        "site": site or None,
                        "incident_associe": associe,
                    }
                )
            return resultats
        statut = etat if etat in ("en_cours", "resolu") else None
        if etat and statut is None:
            raise ErreurMetier("DONNEES_INVALIDES", "L'état indiqué n'est pas valide.")
        incidents = rechercher_incidents(
            session,
            utilisateur,
            site_id=site_id,
            periode_jours=periode_jours,
            statut=statut,
            texte=texte,
        )
        return [
            {
                "identifiant": incident.id,
                "nom": incident.titre,
                "etat": incident.statut.value,
                "site": incident.site.nom,
                "incident_associe": incident.id,
            }
            for incident in incidents
        ]

    return _executer(_action)


@mcp.tool(annotations={"readOnlyHint": True})
def consulter_tickets(
    numero: Annotated[
        str | None,
        Field(
            description=(
                "Numéro d'un ticket précis, forme INC-1021. "
                "Omettre pour lister les tickets visibles. Exemple : INC-1038."
            )
        ),
    ] = None,
    statut: Annotated[
        StatutTicketLit | None,
        Field(
            description=(
                "Filtre de statut. Valeurs : ouvert, en_cours, resolu, cloture, rouvert. "
                "Omettre pour tous les statuts. Exemple : en_cours."
            )
        ),
    ] = None,
    categorie: Annotated[
        CategorieLit | None,
        Field(
            description=(
                "Filtre de catégorie. Valeurs : reseau, vpn, messagerie, imprimante, "
                "compte, logiciel, materiel, securite. Omettre pour toutes. Exemple : vpn."
            )
        ),
    ] = None,
    periode_jours: Annotated[
        int | None,
        Field(
            description=(
                "Tickets créés depuis ce nombre de jours. Entier positif ou zéro. "
                "Omettre pour tout l'historique visible. Exemple : 7."
            ),
            ge=0,
        ),
    ] = None,
) -> list[dict]:
    """Consulte un ticket ou liste les tickets visibles par l'appelant.

    À utiliser pour connaître le statut, la priorité, l'échéance et l'historique.
    Un utilisateur ne voit que ses tickets ; le ticket d'autrui est introuvable.
    Lecture seule. L'identité vient du jeton.
    """

    def _action(session, utilisateur):
        if numero:
            tickets = [obtenir_ticket(session, utilisateur, numero)]
        else:
            tickets = lister_tickets(
                session,
                utilisateur,
                statut=statut,
                categorie=categorie,
                periode_jours=periode_jours,
            )
        return [_fiche_ticket(ticket) for ticket in tickets]

    return _executer(_action)


@mcp.tool(annotations={"readOnlyHint": True})
def evaluer_priorite(
    impact: Annotated[
        NiveauLit,
        Field(
            description=(
                "Nombre de personnes touchées. 1 : une personne. 2 : de 2 à 19. "
                "3 : 20 personnes ou plus, ou un site entier. Exemple : 1."
            )
        ),
    ],
    urgence: Annotated[
        NiveauLit,
        Field(
            description=(
                "Urgence de la panne. 1 : faible. 2 : moyenne. 3 : élevée. Exemple : 3."
            )
        ),
    ],
    service_id: Annotated[
        str | None,
        Field(
            description=(
                "Identifiant du service concerné, forme SRV-VPN. Un service critique "
                "ajoute 1 au score. Omettre si inconnu. Exemple : SRV-VPN."
            )
        ),
    ] = None,
    categorie: Annotated[
        CategorieLit | None,
        Field(
            description=(
                "Catégorie du ticket. Une catégorie securite vaut au minimum P2. "
                "Valeurs : reseau, vpn, messagerie, imprimante, compte, logiciel, "
                "materiel, securite. Exemple : vpn."
            )
        ),
    ] = None,
) -> dict:
    """Calcule la priorité et l'échéance selon la matrice, sans rien enregistrer.

    À utiliser avant de créer un ticket ou d'expliquer un délai. Le serveur
    applique toujours cette matrice à la création. Lecture seule.
    """

    def _action(session, utilisateur):
        evaluation = evaluer_priorite_service(
            session,
            utilisateur,
            impact,
            urgence,
            service_id=service_id,
            categorie=categorie,
        )
        return {
            "priorite": evaluation["priorite"],
            "echeance": _iso(evaluation["echeance"]),
            "explication": evaluation["explication"],
        }

    return _executer(_action)


@mcp.tool(annotations={"readOnlyHint": False})
def enregistrer_ticket(
    operation: Annotated[
        OperationLit,
        Field(
            description=(
                "Écriture demandée. Valeurs : creer, completer, cloturer, rouvrir, "
                "signaler_incident, modifier_priorite, reaffecter. Les deux dernières "
                "sont réservées au technicien et à l'administrateur. "
                "Toute écriture attend la confirmation de l'utilisateur. Exemple : cloturer."
            )
        ),
    ],
    numero: Annotated[
        str | None,
        Field(
            description=(
                "Numéro du ticket concerné, forme INC-1038. Obligatoire sauf pour "
                "creer et signaler_incident. Exemple : INC-1038."
            )
        ),
    ] = None,
    titre: Annotated[
        str | None,
        Field(description="Titre court du ticket, obligatoire à la création. Exemple : VPN inaccessible."),
    ] = None,
    description: Annotated[
        str | None,
        Field(
            description=(
                "Description de la panne, obligatoire à la création. "
                "Exemple : Le tunnel VPN se coupe toutes les dix minutes."
            )
        ),
    ] = None,
    categorie: Annotated[
        CategorieLit | None,
        Field(
            description=(
                "Catégorie du ticket. Valeurs : reseau, vpn, messagerie, imprimante, "
                "compte, logiciel, materiel, securite. Obligatoire à la création. Exemple : vpn."
            )
        ),
    ] = None,
    impact: Annotated[
        NiveauLit | None,
        Field(description="Impact 1, 2 ou 3. Obligatoire à la création. Exemple : 1."),
    ] = None,
    urgence: Annotated[
        NiveauLit | None,
        Field(description="Urgence 1, 2 ou 3. Obligatoire à la création. Exemple : 3."),
    ] = None,
    priorite: Annotated[
        PrioriteLit | None,
        Field(
            description=(
                "Priorité proposée, P1 à P4. À la création le serveur recalcule "
                "toujours la sienne. Pour modifier_priorite, réservé au technicien. "
                "Exemple : P2."
            )
        ),
    ] = None,
    equipement_id: Annotated[
        str | None,
        Field(
            description=(
                "Équipement concerné, forme EQ-001. À la création, equipement_id ou "
                "service_id est obligatoire. Exemple : EQ-001."
            )
        ),
    ] = None,
    service_id: Annotated[
        str | None,
        Field(
            description=(
                "Service concerné, forme SRV-VPN. À la création, equipement_id ou "
                "service_id est obligatoire. Exemple : SRV-VPN."
            )
        ),
    ] = None,
    symptomes: Annotated[
        str | None,
        Field(description="Symptômes observés, ajoutés à la description. Exemple : Coupure du tunnel."),
    ] = None,
    essais_realises: Annotated[
        str | None,
        Field(
            description=(
                "Essais déjà tentés par l'utilisateur. Exemple : Redémarrage du client VPN."
            )
        ),
    ] = None,
    commentaire: Annotated[
        str | None,
        Field(description="Commentaire joint à l'opération. Exemple : Résolu de mon côté."),
    ] = None,
    technicien_id: Annotated[
        str | None,
        Field(
            description=(
                "Identifiant du technicien pour reaffecter, par exemple amal. "
                "Omettre pour remettre le ticket dans la file non affectée."
            )
        ),
    ] = None,
    incident_id: Annotated[
        str | None,
        Field(
            description=(
                "Incident global pour signaler_incident, forme PAN-001. "
                "À utiliser quand un incident est déjà en cours sur le même service et le même site. "
                "Exemple : PAN-001."
            )
        ),
    ] = None,
) -> dict:
    """Enregistre une écriture sur un ticket ou un incident, après confirmation.

    À utiliser seulement quand l'utilisateur a confirmé. Ne jamais y passer
    l'identité ni le rôle : ils viennent du jeton. Le serveur applique les
    droits, les transitions et la matrice de priorité.
    """

    def _action(session, utilisateur):
        if operation == "creer":
            cree = creer_ticket(
                session,
                utilisateur,
                titre=titre or "",
                description=description or "",
                categorie=categorie or "",
                impact=impact if impact is not None else 0,
                urgence=urgence if urgence is not None else 0,
                equipement_id=equipement_id,
                service_id=service_id,
                priorite=priorite,
                incident_id=incident_id,
                symptomes=symptomes,
                essais_realises=essais_realises,
            )
            return {
                "numero": cree["numero"],
                "statut": cree["statut"],
                "priorite": cree["priorite"],
                "echeance": _iso(cree["echeance"]),
                "message": cree["message"],
            }
        if operation == "signaler_incident":
            if not incident_id:
                raise ErreurMetier("DONNEES_INVALIDES", "L'incident est obligatoire.")
            incident = signaler_incident(session, utilisateur, incident_id)
            return {
                "numero": incident.id,
                "statut": incident.statut.value,
                "priorite": None,
                "echeance": None,
                "message": "Signalement enregistré, sans création de ticket.",
            }
        if not numero:
            raise ErreurMetier("DONNEES_INVALIDES", "Le numéro de ticket est obligatoire.")
        if operation == "completer":
            ticket = completer_ticket(
                session,
                utilisateur,
                numero,
                titre=titre,
                description=description,
                categorie=categorie,
                impact=impact,
                urgence=urgence,
                symptomes=symptomes,
                essais_realises=essais_realises,
                commentaire=commentaire,
            )
            return _resultat_ecriture(ticket, "Ticket complété.")
        if operation == "cloturer":
            ticket = cloturer_ticket(session, utilisateur, numero, commentaire=commentaire)
            return _resultat_ecriture(ticket, "Ticket clôturé.")
        if operation == "rouvrir":
            ticket = rouvrir_ticket(session, utilisateur, numero, commentaire=commentaire)
            return _resultat_ecriture(ticket, "Ticket rouvert.")
        if operation == "modifier_priorite":
            ticket = modifier_priorite(
                session,
                utilisateur,
                numero,
                priorite=priorite,
                impact=impact,
                urgence=urgence,
                commentaire=commentaire,
            )
            return _resultat_ecriture(ticket, "Priorité mise à jour.")
        ticket = reaffecter_ticket(
            session, utilisateur, numero, technicien_id, commentaire=commentaire
        )
        return _resultat_ecriture(ticket, "Affectation mise à jour.")

    return _executer(_action)
