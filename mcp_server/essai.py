"""Essai manuel du serveur MCP : python -m mcp_server.essai"""

import asyncio
import os
import time

import jwt
from fastmcp.client import Client
from fastmcp.client.auth import BearerAuth

from core.config import MCP_JWT_SECRET, MCP_URL


def _jeton_demo() -> str:
    if len(MCP_JWT_SECRET) < 32:
        raise RuntimeError("MCP_JWT_SECRET doit contenir au moins 32 caractères.")
    return jwt.encode(
        {
            "sub": "imane",
            "role": "utilisateur",
            "iss": "resolvit-backend",
            "aud": "resolvit-mcp",
            "exp": int(time.time()) + 300,
        },
        MCP_JWT_SECRET,
        algorithm="HS256",
    )


async def _essai() -> None:
    url = os.getenv("MCP_URL", MCP_URL)
    print(f"Connexion à {url} (jeton non affiché).")
    async with Client(url, auth=BearerAuth(_jeton_demo()), timeout=30) as client:
        outils = await client.list_tools()
        print("Outils :", ", ".join(outil.name for outil in outils))
        tickets = await client.call_tool("consulter_tickets", {"numero": "INC-1038"})
        print("Lecture INC-1038 :", tickets.data)
        priorite = await client.call_tool(
            "evaluer_priorite",
            {"impact": 1, "urgence": 3, "service_id": "SRV-VPN", "categorie": "vpn"},
        )
        print("Priorité VPN :", priorite.data)


def main() -> None:
    asyncio.run(_essai())


if __name__ == "__main__":
    main()
