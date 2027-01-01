"""Routes tickets : lecture et écriture déléguées à core/services."""

from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.auth import utilisateur_courant
from core.base import get_session
from core.modeles import Ticket, Utilisateur
from core.services.priorite import evaluer_priorite
from core.services.tickets import (
    ajouter_commentaire,
    changer_statut,
    consigner_intervention,
    creer_ticket,
    lister_tickets,
    modifier_priorite,
    obtenir_ticket,
    reaffecter_ticket,
    transitions_autorisees,
)

router = APIRouter()


class CreationTicket(BaseModel):
    titre: str
    description: str
    categorie: str
    impact: int
    urgence: int
    equipement_id: str | None = None
    service_id: str | None = None
    symptomes: str | None = None
    essais_realises: str | None = None


class EvaluationPriorite(BaseModel):
    impact: int
    urgence: int
    service_id: str | None = None
    categorie: str | None = None


class ChangementStatut(BaseModel):
    statut: str
    commentaire: str | None = None


class NouveauCommentaire(BaseModel):
    texte: str = Field(min_length=1)


class NouvelleIntervention(BaseModel):
    compte_rendu: str = Field(min_length=1)


class AffectationTicket(BaseModel):
    technicien_id: str | None = None
    commentaire: str | None = None


class ChangementPriorite(BaseModel):
    priorite: str | None = None
    impact: int | None = None
    urgence: int | None = None
    commentaire: str | None = None


def _iso(valeur: datetime | None) -> str | None:
    if valeur is None:
        return None
    return valeur.isoformat()


def _essais(description: str) -> str | None:
    marqueur = "Essais déjà réalisés :"
    if marqueur not in description:
        return None
    texte = description.split(marqueur, 1)[1].strip()
    return texte or None


def _personne(utilisateur: Utilisateur | None) -> dict | None:
    if utilisateur is None:
        return None
    return {"id": utilisateur.id, "nom": utilisateur.nom}


def _resume(ticket: Ticket) -> dict:
    return {
        "numero": ticket.numero,
        "titre": ticket.titre,
        "categorie": ticket.categorie.value,
        "statut": ticket.statut.value,
        "priorite": ticket.priorite.value,
        "demandeur": ticket.demandeur.nom if ticket.demandeur else None,
        "technicien": ticket.technicien.nom if ticket.technicien else None,
        "technicien_id": ticket.technicien_id,
        "echeance": _iso(ticket.echeance),
        "cree_le": _iso(ticket.cree_le),
    }


def _fiche(ticket: Ticket, utilisateur: Utilisateur) -> dict:
    historique = sorted(ticket.historique, key=lambda ligne: (ligne.cree_le, ligne.id))
    commentaires = sorted(ticket.commentaires, key=lambda ligne: (ligne.cree_le, ligne.id))
    interventions = sorted(ticket.interventions, key=lambda ligne: (ligne.cree_le, ligne.id))
    return {
        **_resume(ticket),
        "description": ticket.description,
        "impact": ticket.impact,
        "urgence": ticket.urgence,
        "demandeur": _personne(ticket.demandeur),
        "technicien": _personne(ticket.technicien),
        "equipement": (
            {"id": ticket.equipement.id, "nom": ticket.equipement.nom}
            if ticket.equipement
            else None
        ),
        "service": (
            {"id": ticket.service.id, "nom": ticket.service.nom} if ticket.service else None
        ),
        "incident_id": ticket.incident_id,
        "cloture_le": _iso(ticket.cloture_le),
        "essais_realises": _essais(ticket.description),
        "transitions_autorisees": transitions_autorisees(utilisateur, ticket),
        "historique": [
            {
                "id": ligne.id,
                "action": ligne.action,
                "auteur": ligne.auteur.nom if ligne.auteur else ligne.auteur_id,
                "ancien_statut": ligne.ancien_statut,
                "nouveau_statut": ligne.nouveau_statut,
                "commentaire": ligne.commentaire,
                "cree_le": _iso(ligne.cree_le),
            }
            for ligne in historique
        ],
        "commentaires": [
            {
                "id": ligne.id,
                "auteur": ligne.auteur.nom if ligne.auteur else ligne.auteur_id,
                "texte": ligne.texte,
                "cree_le": _iso(ligne.cree_le),
            }
            for ligne in commentaires
        ],
        "interventions": [
            {
                "id": ligne.id,
                "technicien": ligne.technicien.nom if ligne.technicien else ligne.technicien_id,
                "compte_rendu": ligne.compte_rendu,
                "cree_le": _iso(ligne.cree_le),
            }
            for ligne in interventions
        ],
    }


@router.get("/tickets")
def get_tickets(
    statut: str | None = None,
    priorite: str | None = None,
    categorie: str | None = None,
    tri: str | None = None,
    page: int | None = None,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> list[dict]:
    tickets = lister_tickets(
        session,
        utilisateur,
        statut=statut,
        priorite=priorite,
        categorie=categorie,
        tri=tri,
        page=page,
    )
    return [_resume(ticket) for ticket in tickets]


@router.post("/tickets")
def post_ticket(
    demande: CreationTicket,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    resultat = creer_ticket(
        session,
        utilisateur,
        titre=demande.titre,
        description=demande.description,
        categorie=demande.categorie,
        impact=demande.impact,
        urgence=demande.urgence,
        equipement_id=demande.equipement_id,
        service_id=demande.service_id,
        symptomes=demande.symptomes,
        essais_realises=demande.essais_realises,
    )
    ticket = obtenir_ticket(session, utilisateur, resultat["numero"])
    fiche = _fiche(ticket, utilisateur)
    fiche["message"] = resultat["message"]
    return fiche


@router.post("/tickets/evaluer-priorite")
def post_evaluer_priorite(
    demande: EvaluationPriorite,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    evaluation = evaluer_priorite(
        session,
        utilisateur,
        demande.impact,
        demande.urgence,
        service_id=demande.service_id,
        categorie=demande.categorie,
    )
    return {
        "priorite": evaluation["priorite"],
        "echeance": _iso(evaluation["echeance"]),
        "explication": evaluation["explication"],
    }


@router.get("/tickets/{numero}")
def get_ticket(
    numero: str,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    ticket = obtenir_ticket(session, utilisateur, numero)
    return _fiche(ticket, utilisateur)


@router.post("/tickets/{numero}/statut")
def post_statut(
    numero: str,
    demande: ChangementStatut,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    ticket = changer_statut(
        session, utilisateur, numero, demande.statut, commentaire=demande.commentaire
    )
    return _fiche(ticket, utilisateur)


@router.post("/tickets/{numero}/commentaires")
def post_commentaire(
    numero: str,
    demande: NouveauCommentaire,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    ticket = ajouter_commentaire(session, utilisateur, numero, demande.texte)
    return _fiche(ticket, utilisateur)


@router.post("/tickets/{numero}/interventions")
def post_intervention(
    numero: str,
    demande: NouvelleIntervention,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    ticket = consigner_intervention(session, utilisateur, numero, demande.compte_rendu)
    return _fiche(ticket, utilisateur)


@router.patch("/tickets/{numero}/affectation")
def patch_affectation(
    numero: str,
    demande: AffectationTicket,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    ticket = reaffecter_ticket(
        session,
        utilisateur,
        numero,
        demande.technicien_id,
        commentaire=demande.commentaire,
    )
    return _fiche(ticket, utilisateur)


@router.patch("/tickets/{numero}/priorite")
def patch_priorite(
    numero: str,
    demande: ChangementPriorite,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    ticket = modifier_priorite(
        session,
        utilisateur,
        numero,
        priorite=demande.priorite,
        impact=demande.impact,
        urgence=demande.urgence,
        commentaire=demande.commentaire,
    )
    return _fiche(ticket, utilisateur)
