"""Conversations de l'assistant : droits, historique et journal des outils."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from core.config import MCP_JWT_SECRET
from core.erreurs import ErreurMetier
from core.modeles import Conversation, Message, OperationAgent, Utilisateur, maintenant_utc

DUREE_JETON_MCP = timedelta(minutes=5)
_TICKET = re.compile(r"\bINC-\d+\b")


def _iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def _charger_utilisateur(session: Session, utilisateur: Utilisateur) -> Utilisateur:
    if utilisateur is None:
        raise ErreurMetier("ACCES_REFUSE")
    charge = session.get(Utilisateur, utilisateur.id)
    if charge is None:
        raise ErreurMetier("ACCES_REFUSE")
    return charge


def creer_jeton_mcp(utilisateur: Utilisateur) -> str:
    if len(MCP_JWT_SECRET) < 32:
        raise ErreurMetier("MCP_INDISPONIBLE", "Le secret MCP n'est pas configuré.")
    maintenant = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": utilisateur.id,
            "role": utilisateur.role.value,
            "iss": "resolvit-backend",
            "aud": "resolvit-mcp",
            "iat": int(maintenant.timestamp()),
            "exp": int((maintenant + DUREE_JETON_MCP).timestamp()),
        },
        MCP_JWT_SECRET,
        algorithm="HS256",
    )


def _meta_vide() -> dict:
    return {"sources": [], "outils": [], "confirmation": None, "ticket_numero": None}


def _lire_meta(message: Message) -> dict:
    if not message.sources_json:
        return _meta_vide()
    try:
        data = json.loads(message.sources_json)
    except json.JSONDecodeError:
        return _meta_vide()
    if isinstance(data, list):
        meta = _meta_vide()
        meta["sources"] = data
        return meta
    if not isinstance(data, dict):
        return _meta_vide()
    return {
        "sources": data.get("sources") or [],
        "outils": data.get("outils") or [],
        "confirmation": data.get("confirmation"),
        "ticket_numero": data.get("ticket_numero"),
    }


def _ecrire_meta(message: Message, meta: dict) -> None:
    message.sources_json = json.dumps(meta, ensure_ascii=False)


def extraire_ticket_numero(message: str, outils: list[dict]) -> str | None:
    for outil in outils:
        if outil.get("nom") != "enregistrer_ticket" or not outil.get("succes"):
            continue
        trouve = _TICKET.search(str(outil.get("resultat") or ""))
        if trouve:
            return trouve.group(0)
    trouve = _TICKET.search(message or "")
    return trouve.group(0) if trouve else None


def _options_conversation():
    return (selectinload(Conversation.messages), selectinload(Conversation.operations))


def obtenir_conversation(
    session: Session, utilisateur: Utilisateur, conversation_id: str
) -> Conversation:
    utilisateur = _charger_utilisateur(session, utilisateur)
    conversation = session.scalar(
        select(Conversation)
        .options(*_options_conversation())
        .where(Conversation.id == conversation_id)
    )
    # Même réponse si elle n'existe pas ou appartient à quelqu'un d'autre.
    if conversation is None or conversation.utilisateur_id != utilisateur.id:
        raise ErreurMetier("ACCES_REFUSE", "Cette conversation est introuvable.")
    return conversation


def lister_conversations(session: Session, utilisateur: Utilisateur) -> list[dict]:
    utilisateur = _charger_utilisateur(session, utilisateur)
    conversations = session.scalars(
        select(Conversation)
        .options(selectinload(Conversation.messages))
        .where(Conversation.utilisateur_id == utilisateur.id)
        .order_by(Conversation.cree_le.desc())
    ).all()
    resultat = []
    for conversation in conversations:
        messages = sorted(conversation.messages, key=lambda m: m.id)
        premier = next((message for message in messages if message.role == "utilisateur"), None)
        apercu = premier.contenu if premier else ""
        resultat.append(
            {
                "id": conversation.id,
                "cree_le": _iso(conversation.cree_le),
                "apercu": apercu[:120],
            }
        )
    return resultat


def creer_conversation(session: Session, utilisateur: Utilisateur) -> dict:
    utilisateur = _charger_utilisateur(session, utilisateur)
    conversation = Conversation(id=str(uuid4()), utilisateur_id=utilisateur.id)
    session.add(conversation)
    session.commit()
    session.refresh(conversation)
    return conversation_publique(conversation)


def _message_public(message: Message) -> dict:
    meta = _lire_meta(message)
    return {
        "id": message.id,
        "role": message.role,
        "contenu": message.contenu,
        "sources": meta["sources"],
        "outils": meta["outils"],
        "confirmation": meta["confirmation"],
        "ticket_numero": meta["ticket_numero"],
        "cree_le": _iso(message.cree_le),
    }


def conversation_publique(conversation: Conversation) -> dict:
    messages = sorted(conversation.messages, key=lambda m: m.id)
    confirmation = None
    for message in reversed(messages):
        meta = _lire_meta(message)
        if meta["confirmation"]:
            confirmation = meta["confirmation"]
            break
    return {
        "id": conversation.id,
        "cree_le": _iso(conversation.cree_le),
        "messages": [_message_public(message) for message in messages],
        "confirmation": confirmation,
    }


def enregistrer_message_utilisateur(
    session: Session, conversation: Conversation, contenu: str
) -> Message:
    message = Message(
        conversation_id=conversation.id,
        role="utilisateur",
        contenu=contenu,
        cree_le=maintenant_utc(),
    )
    session.add(message)
    session.commit()
    session.refresh(message)
    return message


def enregistrer_reponse_agent(
    session: Session,
    conversation: Conversation,
    utilisateur: Utilisateur,
    reponse,
    confirmation_id: str | None = None,
) -> Message:
    outils = [appel.model_dump() for appel in reponse.outils]
    sources = [source.model_dump() for source in reponse.sources]
    confirmation = reponse.confirmation.model_dump() if reponse.confirmation else None
    ticket_numero = extraire_ticket_numero(reponse.message, outils)
    message = Message(
        conversation_id=conversation.id,
        role="assistant",
        contenu=reponse.message,
        cree_le=maintenant_utc(),
    )
    _ecrire_meta(
        message,
        {
            "sources": sources,
            "outils": outils,
            "confirmation": confirmation,
            "ticket_numero": ticket_numero,
        },
    )
    session.add(message)
    for appel in reponse.outils:
        session.add(
            OperationAgent(
                conversation_id=conversation.id,
                utilisateur_id=utilisateur.id,
                nom_outil=appel.nom,
                parametres_json=json.dumps(appel.parametres, ensure_ascii=False),
                resultat=appel.resultat,
                succes=appel.succes,
                duree_ms=appel.duree_ms,
                confirmation_id=confirmation_id,
            )
        )
    session.commit()
    session.refresh(message)
    return message


def confirmation_en_attente(conversation: Conversation) -> tuple[Message, dict] | None:
    messages = sorted(conversation.messages, key=lambda m: m.id)
    for message in reversed(messages):
        meta = _lire_meta(message)
        confirmation = meta.get("confirmation")
        if confirmation:
            return message, confirmation
    return None


def consommer_confirmation(
    session: Session, conversation: Conversation, confirmation_id: str
) -> dict:
    session.refresh(conversation)
    session.expire(conversation, ["messages"])
    en_attente = confirmation_en_attente(conversation)
    if en_attente is None:
        raise ErreurMetier(
            "DONNEES_INVALIDES",
            "Aucune confirmation n'est en attente pour cette conversation.",
        )
    message, confirmation = en_attente
    if confirmation.get("id") != confirmation_id:
        raise ErreurMetier(
            "DONNEES_INVALIDES",
            "L'identifiant de confirmation ne correspond pas à l'opération en attente.",
        )
    meta = _lire_meta(message)
    meta["confirmation"] = None
    _ecrire_meta(message, meta)
    session.commit()
    return confirmation


def restaurer_confirmation(
    session: Session, message_id: int, confirmation: dict
) -> None:
    message = session.get(Message, message_id)
    if message is None:
        return
    meta = _lire_meta(message)
    if meta.get("confirmation") is None:
        meta["confirmation"] = confirmation
        _ecrire_meta(message, meta)
        session.commit()


def abandonner_confirmation(session: Session, conversation: Conversation) -> None:
    en_attente = confirmation_en_attente(conversation)
    if en_attente is None:
        return
    message, _confirmation = en_attente
    meta = _lire_meta(message)
    meta["confirmation"] = None
    _ecrire_meta(message, meta)
    session.commit()
