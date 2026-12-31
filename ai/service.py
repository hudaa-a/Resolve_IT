"""Point d'entrée de l'agent. Réponses factices tant que l'agent n'est pas branché."""

from ai.schemas import ContexteUtilisateur, ReponseAgent


async def discuter(conversation_id: str, message: str, ctx: ContexteUtilisateur) -> ReponseAgent:
    return ReponseAgent(message="Réponse factice : l'agent n'est pas encore branché.")


async def confirmer(
    conversation_id: str, confirmation_id: str, accepte: bool, ctx: ContexteUtilisateur
) -> ReponseAgent:
    if accepte:
        return ReponseAgent(message="Confirmation factice : opération acceptée.")
    return ReponseAgent(message="Confirmation factice : opération refusée.")
