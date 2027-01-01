"""Tests contre le vrai serveur MCP : découverte, lecture, écriture, droits, jetons."""

import asyncio
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import jwt
import pytest
from fastmcp.client import Client
from fastmcp.client.auth import BearerAuth
from fastmcp.exceptions import ToolError
from sqlalchemy import select

from ai.client_mcp import outils_mcp
from ai.schemas import ContexteUtilisateur
from core.base import SessionLocal
from core.erreurs import ErreurMetier
from core.modeles import StatutTicket, Ticket
from scripts.init_db import initialiser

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
    raise TimeoutError(f"Le serveur MCP n'écoute pas le port {port}.")


def _jeton(
    secret: str,
    utilisateur: str = "imane",
    role: str = "utilisateur",
    expire: int | None = None,
) -> str:
    return jwt.encode(
        {
            "sub": utilisateur,
            "role": role,
            "iss": "resolvit-backend",
            "aud": "resolvit-mcp",
            "exp": expire if expire is not None else int(time.time()) + 300,
        },
        secret,
        algorithm="HS256",
    )


def _contexte(secret: str, utilisateur: str = "imane", nom: str = "Imane") -> ContexteUtilisateur:
    return ContexteUtilisateur(
        id=utilisateur,
        nom=nom,
        role="utilisateur",
        site="Casablanca",
        jeton_mcp=_jeton(secret, utilisateur),
    )


def _lancer(module: str, env: dict) -> subprocess.Popen:
    return subprocess.Popen(
        [sys.executable, "-m", module],
        cwd=RACINE,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def _arreter(proc: subprocess.Popen) -> None:
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


@pytest.fixture
def vrai_mcp():
    initialiser(reset=True)
    port = _port_libre()
    secret = os.environ["MCP_JWT_SECRET"]
    env = os.environ.copy()
    env["MCP_JWT_SECRET"] = secret
    env["MCP_URL"] = f"http://127.0.0.1:{port}/mcp"
    env["DATABASE_URL"] = os.environ["DATABASE_URL"]
    proc = _lancer("mcp_server", env)
    try:
        _attendre_port(port)
        yield env
    finally:
        _arreter(proc)


async def _appeler(url: str, jeton: str, nom: str, arguments: dict):
    async with Client(url, auth=BearerAuth(jeton), timeout=30) as client:
        resultat = await client.call_tool(nom, arguments)
        return resultat.data


def test_decouvre_les_quatre_outils(vrai_mcp, monkeypatch):
    monkeypatch.setenv("MCP_URL", vrai_mcp["MCP_URL"])
    ctx = _contexte(vrai_mcp["MCP_JWT_SECRET"])

    async def _lister():
        async with outils_mcp(ctx) as outils:
            return {outil.name for outil in outils}

    assert asyncio.run(_lister()) == OUTILS_ATTENDUS


def test_lecture_ticket_imane(vrai_mcp):
    donnees = asyncio.run(
        _appeler(
            vrai_mcp["MCP_URL"],
            _jeton(vrai_mcp["MCP_JWT_SECRET"]),
            "consulter_tickets",
            {"numero": "INC-1038"},
        )
    )
    assert len(donnees) == 1
    assert donnees[0]["numero"] == "INC-1038"
    assert donnees[0]["statut"] == "en_cours"
    assert donnees[0]["titre"] == "VPN intermittent"


def test_cloture_change_la_base(vrai_mcp):
    resultat = asyncio.run(
        _appeler(
            vrai_mcp["MCP_URL"],
            _jeton(vrai_mcp["MCP_JWT_SECRET"]),
            "enregistrer_ticket",
            {"operation": "cloturer", "numero": "INC-1038", "commentaire": "Résolu."},
        )
    )
    assert resultat["numero"] == "INC-1038"
    assert resultat["statut"] == "cloture"
    with SessionLocal() as session:
        ticket = session.scalar(select(Ticket).where(Ticket.numero == "INC-1038"))
        assert ticket is not None
        assert ticket.statut == StatutTicket.cloture


def test_ticket_d_autrui_introuvable(vrai_mcp):
    with pytest.raises(ToolError) as exc:
        asyncio.run(
            _appeler(
                vrai_mcp["MCP_URL"],
                _jeton(vrai_mcp["MCP_JWT_SECRET"]),
                "consulter_tickets",
                {"numero": "INC-1042"},
            )
        )
    assert str(exc.value).startswith("TICKET_INTROUVABLE:")


def test_ticket_deja_cloture(vrai_mcp):
    with pytest.raises(ToolError) as exc:
        asyncio.run(
            _appeler(
                vrai_mcp["MCP_URL"],
                _jeton(vrai_mcp["MCP_JWT_SECRET"], utilisateur="reda", role="utilisateur"),
                "enregistrer_ticket",
                {"operation": "cloturer", "numero": "INC-1042"},
            )
        )
    assert str(exc.value).startswith("TICKET_DEJA_CLOTURE:")


def test_jeton_invalide_leve_mcp_indisponible(vrai_mcp, monkeypatch):
    monkeypatch.setenv("MCP_URL", vrai_mcp["MCP_URL"])
    ctx = ContexteUtilisateur(
        id="imane",
        nom="Imane",
        role="utilisateur",
        site="Casablanca",
        jeton_mcp="jeton-invalide",
    )

    async def _lister():
        async with outils_mcp(ctx) as outils:
            return outils

    with pytest.raises(ErreurMetier) as exc:
        asyncio.run(_lister())
    assert exc.value.code == "MCP_INDISPONIBLE"


def test_jeton_expire_leve_mcp_indisponible(vrai_mcp, monkeypatch):
    monkeypatch.setenv("MCP_URL", vrai_mcp["MCP_URL"])
    ctx = ContexteUtilisateur(
        id="imane",
        nom="Imane",
        role="utilisateur",
        site="Casablanca",
        jeton_mcp=_jeton(vrai_mcp["MCP_JWT_SECRET"], expire=int(time.time()) - 10),
    )

    async def _lister():
        async with outils_mcp(ctx) as outils:
            return outils

    with pytest.raises(ErreurMetier) as exc:
        asyncio.run(_lister())
    assert exc.value.code == "MCP_INDISPONIBLE"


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


def test_faux_et_vrai_memes_noms_et_parametres(vrai_mcp):
    port_faux = _port_libre()
    env = os.environ.copy()
    env["FAUX_MCP_PORT"] = str(port_faux)
    env["MCP_JWT_SECRET"] = vrai_mcp["MCP_JWT_SECRET"]
    proc = _lancer("tests.faux_mcp", env)
    try:
        _attendre_port(port_faux)
        jeton = _jeton(vrai_mcp["MCP_JWT_SECRET"])

        async def _schemas(url: str) -> dict[str, set[str]]:
            async with Client(url, auth=BearerAuth(jeton), timeout=30) as client:
                outils = await client.list_tools()
                schemas = {}
                for outil in outils:
                    schema = getattr(outil, "input_schema", None) or {}
                    proprietes = schema.get("properties") or {}
                    schemas[outil.name] = set(proprietes)
                return schemas

        vrai = asyncio.run(_schemas(vrai_mcp["MCP_URL"]))
        faux = asyncio.run(_schemas(f"http://127.0.0.1:{port_faux}/mcp"))
        assert set(vrai) == set(faux) == OUTILS_ATTENDUS
        assert vrai == faux
    finally:
        _arreter(proc)
