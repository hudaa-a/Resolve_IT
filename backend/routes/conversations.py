"""Routes des conversations : chaque tour appelle l'agent avec un jeton MCP court."""

import asyncio

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload

from ai.schemas import ContexteUtilisateur
from ai.service import confirmer, discuter
from backend.auth import utilisateur_courant
from core.base import get_session
from core.erreurs import ErreurMetier
from core.modeles import Utilisateur
from core.services.conversations import (
    abandonner_confirmation,
    confirmation_en_attente,
    consommer_confirmation,
    conversation_publique,
    creer_conversation,
    creer_jeton_mcp,
    enregistrer_message_utilisateur,
    enregistrer_reponse_agent,
    lister_conversations,
    obtenir_conversation,
    restaurer_confirmation,
)

router = APIRouter()
_verrous: dict[str, asyncio.Lock] = {}


class DemandeMessage(BaseModel):
    message: str = Field(min_length=1)


class DemandeConfirmation(BaseModel):
    confirmation_id: str = Field(min_length=1)
    accepte: bool


def _verrou(conversation_id: str) -> asyncio.Lock:
    verrou = _verrous.get(conversation_id)
    if verrou is None:
        verrou = asyncio.Lock()
        _verrous[conversation_id] = verrou
    return verrou


def _contexte(utilisateur: Utilisateur) -> ContexteUtilisateur:
    return ContexteUtilisateur(
        id=utilisateur.id,
        nom=utilisateur.nom,
        role=utilisateur.role.value,
        site=utilisateur.site.nom,
        jeton_mcp=creer_jeton_mcp(utilisateur),
    )


def _utilisateur_avec_site(session: Session, utilisateur: Utilisateur) -> Utilisateur:
    charge = session.get(
        Utilisateur, utilisateur.id, options=[joinedload(Utilisateur.site)]
    )
    if charge is None:
        raise ErreurMetier("ACCES_REFUSE", "Session invalide ou expirée.")
    return charge


@router.get("/conversations")
def get_conversations(
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> list[dict]:
    return lister_conversations(session, utilisateur)


@router.post("/conversations")
def post_conversation(
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    return creer_conversation(session, utilisateur)


@router.get("/conversations/{conversation_id}")
def get_conversation(
    conversation_id: str,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    conversation = obtenir_conversation(session, utilisateur, conversation_id)
    return conversation_publique(conversation)


@router.post("/conversations/{conversation_id}/messages")
async def post_message(
    conversation_id: str,
    demande: DemandeMessage,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    texte = demande.message.strip()
    if not texte:
        raise ErreurMetier("DONNEES_INVALIDES", "Le message ne peut pas être vide.")

    async with _verrou(conversation_id):
        utilisateur = _utilisateur_avec_site(session, utilisateur)
        conversation = obtenir_conversation(session, utilisateur, conversation_id)
        try:
            reponse = await discuter(conversation_id, texte, _contexte(utilisateur))
        except ErreurMetier:
            raise
        except Exception as exc:
            raise ErreurMetier("IA_INDISPONIBLE") from exc
        conversation = obtenir_conversation(session, utilisateur, conversation_id)
        if confirmation_en_attente(conversation):
            # Un nouveau message vaut refus de l'opération en attente.
            abandonner_confirmation(session, conversation)
            conversation = obtenir_conversation(session, utilisateur, conversation_id)
        enregistrer_message_utilisateur(session, conversation, texte)
        enregistrer_reponse_agent(session, conversation, utilisateur, reponse)
        return reponse.model_dump()


@router.post("/conversations/{conversation_id}/confirmation")
async def post_confirmation(
    conversation_id: str,
    demande: DemandeConfirmation,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    async with _verrou(conversation_id):
        utilisateur = _utilisateur_avec_site(session, utilisateur)
        conversation = obtenir_conversation(session, utilisateur, conversation_id)
        en_attente = confirmation_en_attente(conversation)
        if en_attente is None:
            raise ErreurMetier(
                "DONNEES_INVALIDES",
                "Aucune confirmation n'est en attente pour cette conversation.",
            )
        message, _confirmation = en_attente
        confirmation = consommer_confirmation(
            session, conversation, demande.confirmation_id
        )
        try:
            reponse = await confirmer(
                conversation_id,
                demande.confirmation_id,
                demande.accepte,
                _contexte(utilisateur),
            )
        except Exception:
            restaurer_confirmation(session, message.id, confirmation)
            raise
        enregistrer_reponse_agent(
            session,
            conversation,
            utilisateur,
            reponse,
            confirmation_id=demande.confirmation_id,
        )
        return reponse.model_dump()
