"""Création du modèle de langage à partir de LLM_MODEL."""

import os

from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel

from core.config import LLM_MODEL
from core.erreurs import ErreurMetier


def creer_modele() -> BaseChatModel:
    nom = os.getenv("LLM_MODEL", LLM_MODEL).strip()
    if not nom:
        raise ErreurMetier("IA_INDISPONIBLE", "L'assistant est indisponible.")
    kwargs: dict = {}
    # Les modèles OpenAI récents exposent le texte dans des blocs : l'API Responses le permet.
    if nom.startswith("openai:"):
        kwargs["use_responses_api"] = True
    try:
        return init_chat_model(nom, **kwargs)
    except Exception as exc:
        raise ErreurMetier("IA_INDISPONIBLE", "L'assistant est indisponible.") from exc
