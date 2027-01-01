"""Prompts de l'agent."""

from ai.prompts.procedure import PROMPT_PROCEDURE
from ai.prompts.questionnement import PROMPT_QUESTIONNEMENT
from ai.prompts.systeme import profil_texte, prompt_systeme
from ai.prompts.ticket import PROMPT_TICKET

__all__ = [
    "PROMPT_PROCEDURE",
    "PROMPT_QUESTIONNEMENT",
    "PROMPT_TICKET",
    "profil_texte",
    "prompt_systeme",
]
