"""Faux serveur MCP, faux modèle et mémoire isolée pour les tests de l'agent."""

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import jwt
import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

from ai.schemas import ContexteUtilisateur

RACINE = Path(__file__).resolve().parents[2]


class ModeleFactice(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


def jeton_mcp(secret: str, utilisateur: str = "imane", role: str = "utilisateur") -> str:
    return jwt.encode(
        {
            "sub": utilisateur,
            "role": role,
            "iss": "resolvit-backend",
            "aud": "resolvit-mcp",
            "exp": int(time.time()) + 300,
        },
        secret,
        algorithm="HS256",
    )


def contexte(secret: str, utilisateur: str = "imane", nom: str = "Imane") -> ContexteUtilisateur:
    return ContexteUtilisateur(
        id=utilisateur,
        nom=nom,
        role="utilisateur",
        site="Casablanca",
        jeton_mcp=jeton_mcp(secret, utilisateur),
    )


def appel_outil(nom: str, args: dict, identifiant: str = "1") -> AIMessage:
    return AIMessage(content="", tool_calls=[{"name": nom, "args": args, "id": identifiant}])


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


@pytest.fixture
def memoire_agent(tmp_path, monkeypatch):
    chemin = tmp_path / "agent.db"
    monkeypatch.setattr("ai.agent.memoire.CHEMIN_MEMOIRE", chemin)
    return chemin


@pytest.fixture
def faux_mcp(monkeypatch):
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
        monkeypatch.setenv("MCP_URL", env["MCP_URL"])
        yield env
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


@pytest.fixture
def brancher_modele(monkeypatch):
    def _brancher(messages: list) -> ModeleFactice:
        modele = ModeleFactice(messages=iter(messages))
        monkeypatch.setattr("ai.agent.execution.creer_modele", lambda: modele)
        return modele

    return _brancher
