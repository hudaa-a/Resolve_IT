"""Journal des appels d'outils réellement exécutés pendant un tour."""

import time
from typing import Any

from langchain.agents.middleware import AgentMiddleware
from langchain_core.messages import ToolMessage
from langgraph.types import Command

from ai.schemas import AppelOutil

_CLES_SENSIBLES = {"jeton", "jeton_mcp", "token", "mot_de_passe", "password", "secret"}


def _parametres_surs(args: dict[str, Any] | None) -> dict:
    propres = {}
    for cle, valeur in (args or {}).items():
        if str(cle).lower() in _CLES_SENSIBLES:
            continue
        propres[cle] = valeur
    return propres


def _texte_resultat(resultat: ToolMessage | Command | Any) -> tuple[str, bool]:
    if isinstance(resultat, ToolMessage):
        succes = getattr(resultat, "status", "success") != "error"
        return str(resultat.text), succes
    return str(resultat), True


class JournalTour(AgentMiddleware):
    """Enregistre nom, paramètres, résumé, succès et durée de chaque outil exécuté."""

    def __init__(self) -> None:
        super().__init__()
        self.appels: list[AppelOutil] = []

    def wrap_tool_call(self, request, handler):
        debut = time.perf_counter()
        resultat = handler(request)
        self._noter(request, resultat, debut)
        return resultat

    async def awrap_tool_call(self, request, handler):
        debut = time.perf_counter()
        resultat = await handler(request)
        self._noter(request, resultat, debut)
        return resultat

    def noter(
        self,
        nom: str,
        parametres: dict[str, Any] | None,
        resultat: str,
        succes: bool,
        duree_ms: int,
    ) -> None:
        self.appels.append(
            AppelOutil(
                nom=nom,
                parametres=_parametres_surs(parametres),
                resultat=resultat[:500],
                succes=succes,
                duree_ms=max(0, duree_ms),
            )
        )

    def _noter(self, request, resultat, debut: float) -> None:
        texte, succes = _texte_resultat(resultat)
        self.appels.append(
            AppelOutil(
                nom=request.tool_call["name"],
                parametres=_parametres_surs(request.tool_call.get("args")),
                resultat=texte[:500],
                succes=succes,
                duree_ms=max(0, int((time.perf_counter() - debut) * 1000)),
            )
        )
