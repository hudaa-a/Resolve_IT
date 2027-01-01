"""Routes administration : comptes, journal de l'agent et statistiques."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.auth import utilisateur_courant
from core.base import get_session
from core.modeles import Utilisateur
from core.services.administration import (
    creer_compte,
    lister_comptes,
    lister_journal,
    modifier_compte,
    statistiques_tickets,
)

router = APIRouter()


class CreationCompte(BaseModel):
    identifiant: str = Field(min_length=1)
    nom: str = Field(min_length=1)
    mot_de_passe: str = Field(min_length=1)
    role: str
    site_id: str
    teletravail: bool = False


class ModificationCompte(BaseModel):
    role: str | None = None
    actif: bool | None = None


@router.get("/utilisateurs")
def get_utilisateurs(
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> list[dict]:
    return lister_comptes(session, utilisateur)


@router.post("/utilisateurs")
def post_utilisateur(
    creation: CreationCompte,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    return creer_compte(
        session,
        utilisateur,
        identifiant=creation.identifiant,
        nom=creation.nom,
        mot_de_passe=creation.mot_de_passe,
        role=creation.role,
        site_id=creation.site_id,
        teletravail=creation.teletravail,
    )


@router.patch("/utilisateurs/{compte_id}")
def patch_utilisateur(
    compte_id: str,
    modification: ModificationCompte,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    return modifier_compte(
        session,
        utilisateur,
        compte_id,
        role=modification.role,
        actif=modification.actif,
    )


@router.get("/journal-agent")
def get_journal_agent(
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> list[dict]:
    return lister_journal(session, utilisateur)


@router.get("/statistiques/tickets")
def get_statistiques_tickets(
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    return statistiques_tickets(session, utilisateur)
