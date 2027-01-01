"""Point d'entrée de l'agent. Les signatures restent celles du contrat."""

from ai.agent import confirmer_tour, discuter_tour
from ai.schemas import ContexteUtilisateur, ReponseAgent


async def discuter(conversation_id: str, message: str, ctx: ContexteUtilisateur) -> ReponseAgent:
    return await discuter_tour(conversation_id, message, ctx)


async def confirmer(
    conversation_id: str, confirmation_id: str, accepte: bool, ctx: ContexteUtilisateur
) -> ReponseAgent:
    return await confirmer_tour(conversation_id, confirmation_id, accepte, ctx)
