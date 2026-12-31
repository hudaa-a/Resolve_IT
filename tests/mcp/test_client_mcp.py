"""Le client MCP découvre les quatre outils du faux serveur."""

import asyncio
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import jwt
import pytest

from ai.client_mcp import outils_mcp
from ai.schemas import ContexteUtilisateur
from core.erreurs import ErreurMetier

RACINE = Path(__file__).resolve().parents[2]
OUTILS_ATTENDUS = {
    "rechercher_actifs_incidents",
    "consulter_tickets",
    "evaluer_priorite",
    "enregistrer_ticket",
}


def _port_libre() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _attendre_port(port: int, timeout: float = 20) -> None:
    limite = time.time() + timeout
    while time.time() < limite:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.3)
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.1)
    raise TimeoutError(f"Le faux serveur MCP n'écoute pas le port {port}.")


def _jeton(secret: str) -> str:
    return jwt.encode(
        {
            "sub": "imane",
            "role": "utilisateur",
            "iss": "resolvit-backend",
            "aud": "resolvit-mcp",
            "exp": int(time.time()) + 300,
        },
        secret,
        algorithm="HS256",
    )


@pytest.fixture
def faux_mcp():
    port = _port_libre()
    secret = os.environ["MCP_JWT_SECRET"]
    env = os.environ.copy()
    env["FAUX_MCP_PORT"] = str(port)
    env["MCP_JWT_SECRET"] = secret
    env["MCP_URL"] = f"http://127.0.0.1:{port}/mcp"
    proc = subprocess.Popen(
        [sys.executable, "-m", "tests.faux_mcp"],
        cwd=RACINE,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    try:
        _attendre_port(port)
        yield env
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def test_client_decouvre_les_quatre_outils(faux_mcp, monkeypatch):
    monkeypatch.setenv("MCP_URL", faux_mcp["MCP_URL"])
    ctx = ContexteUtilisateur(
        id="imane",
        nom="Imane",
        role="utilisateur",
        site="Casablanca",
        jeton_mcp=_jeton(faux_mcp["MCP_JWT_SECRET"]),
    )

    async def _lister():
        async with outils_mcp(ctx) as outils:
            return {outil.name for outil in outils}

    noms = asyncio.run(_lister())
    assert noms == OUTILS_ATTENDUS


def test_serveur_arrete_leve_mcp_indisponible(monkeypatch):
    monkeypatch.setenv("MCP_URL", "http://127.0.0.1:8009/mcp")
    ctx = ContexteUtilisateur(
        id="imane",
        nom="Imane",
        role="utilisateur",
        site="Casablanca",
        jeton_mcp="jeton",
    )

    async def _lister():
        async with outils_mcp(ctx) as outils:
            return outils

    with pytest.raises(ErreurMetier) as exc:
        asyncio.run(_lister())
    assert exc.value.code == "MCP_INDISPONIBLE"
