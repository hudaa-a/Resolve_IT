"""Tickets : création, cycle de vie, droits et historique dans la même transaction."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from core.erreurs import ErreurMetier
from core.modeles import (
    Categorie,
    Commentaire,
    Equipement,
    HistoriqueTicket,
    Intervention,
    Priorite,
    Role,
    Service,
    StatutTicket,
    Ticket,
    Utilisateur,
    maintenant_utc,
)
from core.services.incidents import incident_en_cours
from core.services.priorite import evaluer_priorite, heures_pour_priorite

TRANSITIONS: dict[StatutTicket, set[StatutTicket]] = {
    StatutTicket.ouvert: {StatutTicket.en_cours, StatutTicket.cloture},
    StatutTicket.en_cours: {StatutTicket.resolu, StatutTicket.cloture},
    StatutTicket.resolu: {StatutTicket.cloture, StatutTicket.rouvert},
    StatutTicket.cloture: {StatutTicket.rouvert},
    StatutTicket.rouvert: {StatutTicket.en_cours, StatutTicket.cloture},
}

DELAI_REOUVERTURE = timedelta(days=7)
_ORDRE_PRIORITE = {Priorite.P1: 1, Priorite.P2: 2, Priorite.P3: 3, Priorite.P4: 4}
_TAILLE_PAGE = 20
_ORDRE_TRANSITIONS = (
    StatutTicket.en_cours,
    StatutTicket.resolu,
    StatutTicket.cloture,
    StatutTicket.rouvert,
)


def _utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _charger_utilisateur(session: Session, utilisateur: Utilisateur) -> Utilisateur:
    if utilisateur is None:
        raise ErreurMetier("ACCES_REFUSE")
    charge = session.get(Utilisateur, utilisateur.id)
    if charge is None:
        raise ErreurMetier("ACCES_REFUSE")
    return charge


def _options_ticket():
    return (
        joinedload(Ticket.demandeur),
        joinedload(Ticket.technicien),
        joinedload(Ticket.equipement),
        joinedload(Ticket.service),
        selectinload(Ticket.historique).joinedload(HistoriqueTicket.auteur),
        selectinload(Ticket.interventions).joinedload(Intervention.technicien),
        selectinload(Ticket.commentaires).joinedload(Commentaire.auteur),
    )


def _peut_voir(utilisateur: Utilisateur, ticket: Ticket) -> bool:
    if utilisateur.role == Role.administrateur:
        return True
    if utilisateur.role == Role.utilisateur:
        return ticket.demandeur_id == utilisateur.id
    if utilisateur.role == Role.technicien:
        return ticket.technicien_id is None or ticket.technicien_id == utilisateur.id
    return False


def obtenir_ticket(session: Session, utilisateur: Utilisateur, numero: str) -> Ticket:
    utilisateur = _charger_utilisateur(session, utilisateur)
    ticket = session.scalar(
        select(Ticket).options(*_options_ticket()).where(Ticket.numero == numero)
    )
    # Même code si le ticket n'existe pas ou appartient à quelqu'un d'autre.
    if ticket is None or not _peut_voir(utilisateur, ticket):
        raise ErreurMetier("TICKET_INTROUVABLE")
    return ticket


def transitions_autorisees(utilisateur: Utilisateur, ticket: Ticket) -> list[str]:
    """Statuts proposables selon le rôle, la table de transitions et le délai de réouverture."""
    cibles = set(TRANSITIONS.get(ticket.statut, set()))
    if ticket.statut == StatutTicket.cloture:
        cloture_le = _utc(ticket.cloture_le)
        if cloture_le is None or maintenant_utc() - cloture_le > DELAI_REOUVERTURE:
            cibles.discard(StatutTicket.rouvert)
    if utilisateur.role == Role.utilisateur:
        cibles &= {StatutTicket.cloture, StatutTicket.rouvert}
    elif utilisateur.role not in (Role.technicien, Role.administrateur):
        return []
    return [statut.value for statut in _ORDRE_TRANSITIONS if statut in cibles]


def lister_tickets(
    session: Session,
    utilisateur: Utilisateur,
    statut: str | None = None,
    priorite: str | None = None,
    categorie: str | None = None,
    periode_jours: int | None = None,
    tri: str | None = None,
    page: int | None = None,
) -> list[Ticket]:
    utilisateur = _charger_utilisateur(session, utilisateur)
    requete = select(Ticket).options(*_options_ticket()).order_by(Ticket.cree_le.desc())

    if utilisateur.role == Role.utilisateur:
        requete = requete.where(Ticket.demandeur_id == utilisateur.id)
    elif utilisateur.role == Role.technicien:
        requete = requete.where(
            (Ticket.technicien_id == utilisateur.id) | (Ticket.technicien_id.is_(None))
        )
    elif utilisateur.role != Role.administrateur:
        raise ErreurMetier("ACCES_REFUSE")

    if statut:
        try:
            requete = requete.where(Ticket.statut == StatutTicket(statut))
        except ValueError as exc:
            raise ErreurMetier("DONNEES_INVALIDES", "Le statut indiqué n'est pas valide.") from exc
    if priorite:
        try:
            requete = requete.where(Ticket.priorite == Priorite(priorite))
        except ValueError as exc:
            raise ErreurMetier("DONNEES_INVALIDES", "La priorité indiquée n'est pas valide.") from exc
    if categorie:
        try:
            requete = requete.where(Ticket.categorie == Categorie(categorie))
        except ValueError as exc:
            raise ErreurMetier("DONNEES_INVALIDES", "La catégorie indiquée n'est pas valide.") from exc
    if periode_jours is not None:
        if periode_jours < 0:
            raise ErreurMetier("DONNEES_INVALIDES", "La période indiquée n'est pas valide.")
        depuis = maintenant_utc() - timedelta(days=periode_jours)
        requete = requete.where(Ticket.cree_le >= depuis)

    tickets = list(session.scalars(requete).unique())
    if tri in (None, "", "creation"):
        pass
    elif tri == "priorite":
        tickets.sort(key=lambda ticket: (_ORDRE_PRIORITE[ticket.priorite], ticket.echeance))
    elif tri == "echeance":
        tickets.sort(key=lambda ticket: ticket.echeance)
    elif tri == "priorite_echeance":
        tickets.sort(key=lambda ticket: (_ORDRE_PRIORITE[ticket.priorite], ticket.echeance))
    else:
        raise ErreurMetier("DONNEES_INVALIDES", "Le tri indiqué n'est pas valide.")

    if page is not None:
        if page < 1:
            raise ErreurMetier("DONNEES_INVALIDES", "La page indiquée n'est pas valide.")
        debut = (page - 1) * _TAILLE_PAGE
        tickets = tickets[debut : debut + _TAILLE_PAGE]
    return tickets


def _prochain_numero(session: Session) -> str:
    numeros = session.scalars(select(Ticket.numero)).all()
    maximum = 1020
    for numero in numeros:
        if numero.startswith("INC-"):
            try:
                maximum = max(maximum, int(numero[4:]))
            except ValueError:
                continue
    return f"INC-{maximum + 1}"


def _ajouter_historique(
    session: Session,
    ticket: Ticket,
    auteur: Utilisateur,
    action: str,
    ancien: StatutTicket | None = None,
    nouveau: StatutTicket | None = None,
    commentaire: str | None = None,
) -> None:
    session.add(
        HistoriqueTicket(
            ticket_numero=ticket.numero,
            auteur_id=auteur.id,
            action=action,
            ancien_statut=ancien.value if ancien else None,
            nouveau_statut=nouveau.value if nouveau else None,
            commentaire=commentaire,
            cree_le=maintenant_utc(),
        )
    )


def _categorie(valeur: Categorie | str) -> Categorie:
    try:
        return Categorie(valeur)
    except ValueError as exc:
        raise ErreurMetier("DONNEES_INVALIDES", "La catégorie indiquée n'est pas valide.") from exc


def _texte_obligatoire(valeur: str | None, nom: str) -> str:
    if valeur is None or not str(valeur).strip():
        raise ErreurMetier("DONNEES_INVALIDES", f"{nom} est obligatoire.")
    return str(valeur).strip()


def _site_du_ticket(
    utilisateur: Utilisateur, equipement: Equipement | None
) -> str:
    if equipement is not None:
        return equipement.site_id
    return utilisateur.site_id


def _verifier_equipement(
    session: Session, utilisateur: Utilisateur, equipement_id: str | None
) -> Equipement | None:
    if not equipement_id:
        return None
    equipement = session.get(Equipement, equipement_id)
    if equipement is None:
        raise ErreurMetier("EQUIPEMENT_INCONNU")
    if utilisateur.role == Role.utilisateur and equipement.utilisateur_id != utilisateur.id:
        raise ErreurMetier("EQUIPEMENT_NON_ATTRIBUE")
    return equipement


def _appliquer_transition(
    ticket: Ticket, cible: StatutTicket, maintenant: datetime
) -> None:
    if ticket.statut == StatutTicket.cloture and cible != StatutTicket.rouvert:
        raise ErreurMetier("TICKET_DEJA_CLOTURE")
    autorisees = TRANSITIONS.get(ticket.statut, set())
    if cible not in autorisees:
        raise ErreurMetier("TRANSITION_INTERDITE")
    if ticket.statut == StatutTicket.cloture and cible == StatutTicket.rouvert:
        cloture_le = _utc(ticket.cloture_le)
        if cloture_le is None or maintenant - cloture_le > DELAI_REOUVERTURE:
            raise ErreurMetier("DELAI_REOUVERTURE_DEPASSE")


def creer_ticket(
    session: Session,
    utilisateur: Utilisateur,
    titre: str,
    description: str,
    categorie: Categorie | str,
    impact: int,
    urgence: int,
    equipement_id: str | None = None,
    service_id: str | None = None,
    priorite: str | None = None,
    incident_id: str | None = None,
    symptomes: str | None = None,
    essais_realises: str | None = None,
) -> dict:
    utilisateur = _charger_utilisateur(session, utilisateur)
    if utilisateur.role not in (Role.utilisateur, Role.technicien, Role.administrateur):
        raise ErreurMetier("ACCES_REFUSE")

    titre = _texte_obligatoire(titre, "Le titre")
    description = _texte_obligatoire(description, "La description")
    cat = _categorie(categorie)

    if not equipement_id and not service_id:
        raise ErreurMetier(
            "DONNEES_INVALIDES",
            "Un équipement ou un service est obligatoire à la création.",
        )

    equipement = _verifier_equipement(session, utilisateur, equipement_id)
    service = None
    if service_id:
        service = session.get(Service, service_id)
        if service is None:
            raise ErreurMetier("DONNEES_INVALIDES", "Le service indiqué est introuvable.")

    if service is not None:
        site_id = _site_du_ticket(utilisateur, equipement)
        doublon = incident_en_cours(session, service.id, site_id)
        if doublon is not None:
            raise ErreurMetier(
                "DOUBLON_INCIDENT",
                details={"incident_id": doublon.id, "service_id": service.id, "site_id": site_id},
            )

    evaluation = evaluer_priorite(
        session, utilisateur, impact, urgence, service_id=service_id, categorie=cat
    )
    maintenant = maintenant_utc()
    texte = description
    if symptomes:
        texte += f"\nSymptômes : {symptomes.strip()}"
    if essais_realises:
        texte += f"\nEssais déjà réalisés : {essais_realises.strip()}"

    message = "Ticket créé."
    if priorite and priorite != evaluation["priorite"]:
        message = (
            f"Ticket créé. La priorité fournie ({priorite}) a été remplacée "
            f"par {evaluation['priorite']} selon la matrice."
        )

    dernier_erreur: Exception | None = None
    for _ in range(8):
        numero = _prochain_numero(session)
        ticket = Ticket(
            numero=numero,
            titre=titre,
            description=texte,
            categorie=cat,
            statut=StatutTicket.ouvert,
            priorite=Priorite(evaluation["priorite"]),
            impact=impact,
            urgence=urgence,
            demandeur_id=utilisateur.id,
            technicien_id=None,
            equipement_id=equipement.id if equipement else None,
            service_id=service.id if service else None,
            incident_id=incident_id,
            cree_le=maintenant,
            echeance=maintenant + timedelta(hours=evaluation["echeance_heures"]),
        )
        session.add(ticket)
        try:
            session.flush()
            _ajouter_historique(
                session,
                ticket,
                utilisateur,
                "creation",
                nouveau=StatutTicket.ouvert,
                commentaire=message,
            )
            session.commit()
            session.refresh(ticket)
            return {
                "numero": ticket.numero,
                "statut": ticket.statut.value,
                "priorite": ticket.priorite.value,
                "echeance": ticket.echeance,
                "message": message,
                "ticket": ticket,
            }
        except IntegrityError as exc:
            dernier_erreur = exc
            session.rollback()
            utilisateur = _charger_utilisateur(session, utilisateur)
            continue

    raise ErreurMetier(
        "DONNEES_INVALIDES",
        "Impossible d'attribuer un numéro de ticket.",
        details={"cause": str(dernier_erreur) if dernier_erreur else ""},
    )


def completer_ticket(
    session: Session,
    utilisateur: Utilisateur,
    numero: str,
    titre: str | None = None,
    description: str | None = None,
    categorie: Categorie | str | None = None,
    impact: int | None = None,
    urgence: int | None = None,
    symptomes: str | None = None,
    essais_realises: str | None = None,
    commentaire: str | None = None,
) -> Ticket:
    utilisateur = _charger_utilisateur(session, utilisateur)
    ticket = obtenir_ticket(session, utilisateur, numero)

    if utilisateur.role == Role.utilisateur and ticket.demandeur_id != utilisateur.id:
        raise ErreurMetier("TICKET_INTROUVABLE")
    if utilisateur.role == Role.technicien:
        raise ErreurMetier("ACCES_REFUSE", "Le technicien complète un ticket par une intervention.")
    if ticket.statut == StatutTicket.cloture:
        raise ErreurMetier("TICKET_DEJA_CLOTURE")

    if titre:
        ticket.titre = titre.strip()
    morceaux = []
    if description:
        morceaux.append(description.strip())
    if symptomes:
        morceaux.append(f"Symptômes : {symptomes.strip()}")
    if essais_realises:
        morceaux.append(f"Essais déjà réalisés : {essais_realises.strip()}")
    if morceaux:
        ticket.description = ticket.description.rstrip() + "\n" + "\n".join(morceaux)
    if categorie:
        ticket.categorie = _categorie(categorie)
    if impact is not None:
        ticket.impact = impact
    if urgence is not None:
        ticket.urgence = urgence
    if impact is not None or urgence is not None or categorie is not None:
        evaluation = evaluer_priorite(
            session,
            utilisateur,
            ticket.impact,
            ticket.urgence,
            service_id=ticket.service_id,
            categorie=ticket.categorie,
        )
        ticket.priorite = Priorite(evaluation["priorite"])
        ticket.echeance = _utc(ticket.cree_le) + timedelta(hours=evaluation["echeance_heures"])

    if commentaire:
        session.add(
            Commentaire(
                ticket_numero=ticket.numero,
                auteur_id=utilisateur.id,
                texte=commentaire.strip(),
                cree_le=maintenant_utc(),
            )
        )

    _ajouter_historique(
        session,
        ticket,
        utilisateur,
        "completion",
        ancien=ticket.statut,
        nouveau=ticket.statut,
        commentaire=commentaire or "Ticket complété.",
    )
    session.commit()
    return obtenir_ticket(session, utilisateur, numero)


def _changer(
    session: Session,
    utilisateur: Utilisateur,
    numero: str,
    cible: StatutTicket,
    commentaire: str | None,
    action: str,
) -> Ticket:
    ticket = obtenir_ticket(session, utilisateur, numero)
    maintenant = maintenant_utc()
    ancien = ticket.statut
    _appliquer_transition(ticket, cible, maintenant)
    ticket.statut = cible
    if cible == StatutTicket.cloture:
        ticket.cloture_le = maintenant
    elif cible == StatutTicket.rouvert:
        ticket.cloture_le = None
        # Nouvelle échéance selon la priorité actuelle et les durées de CONTRATS.md.
        ticket.echeance = maintenant + timedelta(hours=heures_pour_priorite(ticket.priorite))
    _ajouter_historique(
        session,
        ticket,
        utilisateur,
        action,
        ancien=ancien,
        nouveau=cible,
        commentaire=commentaire,
    )
    session.commit()
    return obtenir_ticket(session, utilisateur, numero)


def cloturer_ticket(
    session: Session,
    utilisateur: Utilisateur,
    numero: str,
    commentaire: str | None = None,
) -> Ticket:
    utilisateur = _charger_utilisateur(session, utilisateur)
    ticket = obtenir_ticket(session, utilisateur, numero)
    if utilisateur.role == Role.utilisateur and ticket.demandeur_id != utilisateur.id:
        raise ErreurMetier("TICKET_INTROUVABLE")
    return _changer(session, utilisateur, numero, StatutTicket.cloture, commentaire, "cloture")


def rouvrir_ticket(
    session: Session,
    utilisateur: Utilisateur,
    numero: str,
    commentaire: str | None = None,
) -> Ticket:
    utilisateur = _charger_utilisateur(session, utilisateur)
    ticket = obtenir_ticket(session, utilisateur, numero)
    if utilisateur.role == Role.utilisateur and ticket.demandeur_id != utilisateur.id:
        raise ErreurMetier("TICKET_INTROUVABLE")
    return _changer(session, utilisateur, numero, StatutTicket.rouvert, commentaire, "reouverture")


def changer_statut(
    session: Session,
    utilisateur: Utilisateur,
    numero: str,
    statut: StatutTicket | str,
    commentaire: str | None = None,
) -> Ticket:
    utilisateur = _charger_utilisateur(session, utilisateur)
    try:
        cible = StatutTicket(statut)
    except ValueError as exc:
        raise ErreurMetier("DONNEES_INVALIDES", "Le statut indiqué n'est pas valide.") from exc
    if utilisateur.role == Role.utilisateur:
        if cible == StatutTicket.cloture:
            return cloturer_ticket(session, utilisateur, numero, commentaire=commentaire)
        if cible == StatutTicket.rouvert:
            return rouvrir_ticket(session, utilisateur, numero, commentaire=commentaire)
        raise ErreurMetier("ACCES_REFUSE")
    if utilisateur.role not in (Role.technicien, Role.administrateur):
        raise ErreurMetier("ACCES_REFUSE")
    return _changer(session, utilisateur, numero, cible, commentaire, "statut")


def modifier_priorite(
    session: Session,
    utilisateur: Utilisateur,
    numero: str,
    priorite: Priorite | str | None = None,
    impact: int | None = None,
    urgence: int | None = None,
    commentaire: str | None = None,
) -> Ticket:
    utilisateur = _charger_utilisateur(session, utilisateur)
    if utilisateur.role not in (Role.technicien, Role.administrateur):
        raise ErreurMetier("ACCES_REFUSE")
    ticket = obtenir_ticket(session, utilisateur, numero)
    if ticket.statut == StatutTicket.cloture:
        raise ErreurMetier("TICKET_DEJA_CLOTURE")

    if impact is not None:
        ticket.impact = impact
    if urgence is not None:
        ticket.urgence = urgence

    if priorite is None:
        evaluation = evaluer_priorite(
            session,
            utilisateur,
            ticket.impact,
            ticket.urgence,
            service_id=ticket.service_id,
            categorie=ticket.categorie,
        )
        nouvelle = Priorite(evaluation["priorite"])
        heures = evaluation["echeance_heures"]
    else:
        try:
            nouvelle = Priorite(priorite)
        except ValueError as exc:
            raise ErreurMetier("DONNEES_INVALIDES", "La priorité indiquée n'est pas valide.") from exc
        if ticket.categorie == Categorie.securite and nouvelle in (Priorite.P3, Priorite.P4):
            nouvelle = Priorite.P2
        heures = heures_pour_priorite(nouvelle)
        # Recalcule quand même impact/urgence pour lever IMPACT_INVALIDE si besoin.
        if impact is not None or urgence is not None:
            evaluer_priorite(
                session,
                utilisateur,
                ticket.impact,
                ticket.urgence,
                service_id=ticket.service_id,
                categorie=ticket.categorie,
            )

    ancienne = ticket.priorite
    ticket.priorite = nouvelle
    ticket.echeance = maintenant_utc() + timedelta(hours=heures)
    _ajouter_historique(
        session,
        ticket,
        utilisateur,
        "priorite",
        ancien=ticket.statut,
        nouveau=ticket.statut,
        commentaire=commentaire
        or f"Priorité {ancienne.value} → {nouvelle.value}.",
    )
    session.commit()
    return obtenir_ticket(session, utilisateur, numero)


def reaffecter_ticket(
    session: Session,
    utilisateur: Utilisateur,
    numero: str,
    technicien_id: str | None,
    commentaire: str | None = None,
) -> Ticket:
    utilisateur = _charger_utilisateur(session, utilisateur)
    if utilisateur.role not in (Role.technicien, Role.administrateur):
        raise ErreurMetier("ACCES_REFUSE")
    ticket = obtenir_ticket(session, utilisateur, numero)
    if ticket.statut == StatutTicket.cloture:
        raise ErreurMetier("TICKET_DEJA_CLOTURE")

    if technicien_id:
        cible = session.get(Utilisateur, technicien_id)
        if cible is None or cible.role not in (Role.technicien, Role.administrateur):
            raise ErreurMetier("DONNEES_INVALIDES", "Le technicien indiqué est introuvable.")
        ticket.technicien_id = cible.id
        texte = commentaire or f"Ticket affecté à {cible.nom}."
    else:
        ticket.technicien_id = None
        texte = commentaire or "Ticket remis dans la file non affectée."

    _ajouter_historique(
        session,
        ticket,
        utilisateur,
        "affectation",
        ancien=ticket.statut,
        nouveau=ticket.statut,
        commentaire=texte,
    )
    session.commit()
    # Après réaffectation vers un autre technicien, l'auteur peut ne plus voir le ticket.
    try:
        return obtenir_ticket(session, utilisateur, numero)
    except ErreurMetier:
        ticket = session.scalar(
            select(Ticket).options(*_options_ticket()).where(Ticket.numero == numero)
        )
        assert ticket is not None
        return ticket


def consigner_intervention(
    session: Session,
    utilisateur: Utilisateur,
    numero: str,
    compte_rendu: str,
) -> Ticket:
    utilisateur = _charger_utilisateur(session, utilisateur)
    if utilisateur.role not in (Role.technicien, Role.administrateur):
        raise ErreurMetier("ACCES_REFUSE")
    ticket = obtenir_ticket(session, utilisateur, numero)
    if ticket.statut == StatutTicket.cloture:
        raise ErreurMetier("TICKET_DEJA_CLOTURE")
    texte = _texte_obligatoire(compte_rendu, "Le compte rendu")
    session.add(
        Intervention(
            ticket_numero=ticket.numero,
            technicien_id=utilisateur.id,
            compte_rendu=texte,
            cree_le=maintenant_utc(),
        )
    )
    _ajouter_historique(
        session,
        ticket,
        utilisateur,
        "intervention",
        ancien=ticket.statut,
        nouveau=ticket.statut,
        commentaire=texte,
    )
    session.commit()
    return obtenir_ticket(session, utilisateur, numero)


def ajouter_commentaire(
    session: Session,
    utilisateur: Utilisateur,
    numero: str,
    texte: str,
) -> Ticket:
    utilisateur = _charger_utilisateur(session, utilisateur)
    ticket = obtenir_ticket(session, utilisateur, numero)
    contenu = _texte_obligatoire(texte, "Le commentaire")
    session.add(
        Commentaire(
            ticket_numero=ticket.numero,
            auteur_id=utilisateur.id,
            texte=contenu,
            cree_le=maintenant_utc(),
        )
    )
    _ajouter_historique(
        session,
        ticket,
        utilisateur,
        "commentaire",
        ancien=ticket.statut,
        nouveau=ticket.statut,
        commentaire=contenu,
    )
    session.commit()
    return obtenir_ticket(session, utilisateur, numero)
