"""Mémoire persistante de l'agent dans data/agent.db."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from core.config import RACINE

CHEMIN_MEMOIRE = RACINE / "data" / "agent.db"


def chemin_memoire() -> Path:
    return Path(CHEMIN_MEMOIRE)


@asynccontextmanager
async def ouvrir_memoire() -> AsyncIterator[AsyncSqliteSaver]:
    chemin = chemin_memoire()
    chemin.parent.mkdir(parents=True, exist_ok=True)
    async with AsyncSqliteSaver.from_conn_string(str(chemin)) as saver:
        yield saver
