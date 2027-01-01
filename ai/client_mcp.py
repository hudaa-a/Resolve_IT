"""Connexion au serveur MCP. L'identité voyage dans le jeton, jamais dans un paramètre d'outil."""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastmcp.client import Client
from fastmcp.client.auth import BearerAuth
from langchain.mcp import MCPAdapter
from langchain_core.tools import BaseTool

from ai.schemas import ContexteUtilisateur
from core.config import MCP_URL
from core.erreurs import ErreurMetier

# Délai maximum d'une requête MCP, connexion comprise.
DELAI_MCP_SECONDES = 30


@asynccontextmanager
async def outils_mcp(ctx: ContexteUtilisateur) -> AsyncIterator[list[BaseTool]]:
    connecte = False
    try:
        url = os.getenv("MCP_URL", MCP_URL)
        client = Client(
            url,
            auth=BearerAuth(ctx.jeton_mcp),
            timeout=DELAI_MCP_SECONDES,
            init_timeout=DELAI_MCP_SECONDES,
        )
        async with MCPAdapter(client) as adapter:
            try:
                outils = await adapter.list_tools()
            except Exception as exc:
                raise ErreurMetier(
                    "MCP_INDISPONIBLE",
                    "Le serveur MCP ne répond pas.",
                ) from exc
            connecte = True
            yield outils
    except ErreurMetier:
        raise
    except Exception as exc:
        if connecte:
            raise
        raise ErreurMetier(
            "MCP_INDISPONIBLE",
            "Le serveur MCP ne répond pas.",
        ) from exc
