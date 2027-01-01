"""Scénarios du sujet avec le vrai modèle, le vrai RAG et le vrai serveur MCP."""

from __future__ import annotations

import asyncio
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

from ai.client_mcp import outils_mcp
from ai.service import confirmer, discuter
from core.config import RACINE
from scripts.init_db import initialiser
from tests.agent.conftest import contexte, jeton_mcp

pytestmark = pytest.mark.llm

CHROMA_REEL = RACINE / "data" / "chroma"


def _port_libre() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def _attendre_port(port: int, timeout: float = 25) -> None:
    limite = time.time() + timeout
    while time.time() < limite:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.settimeout(0.3)
            if sock.connect_ex(("127.0.0.1", port)) == 0:
                return
        time.sleep(0.1)
    raise TimeoutError(f"Le serveur MCP n'écoute pas le port {port}.")


@pytest.fixture
def vrai_mcp(monkeypatch, tmp_path):
    initialiser(reset=True)
    port = _port_libre()
    secret = os.environ["MCP_JWT_SECRET"]
    env = os.environ.copy()
    env["MCP_JWT_SECRET"] = secret
    env["MCP_URL"] = f"http://127.0.0.1:{port}/mcp"
    env["DATABASE_URL"] = os.environ["DATABASE_URL"]
    proc = subprocess.Popen(
        [sys.executable, "-m", "mcp_server"],
        cwd=RACINE,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        _attendre_port(port)
        monkeypatch.setenv("MCP_URL", env["MCP_URL"])
        monkeypatch.setenv("CHROMA_DIR", str(CHROMA_REEL))
        monkeypatch.setattr("ai.agent.memoire.CHEMIN_MEMOIRE", tmp_path / "agent.db")
        yield env
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def _ctx(env: dict, utilisateur: str, nom: str, site: str = "Casablanca"):
    ctx = contexte(env["MCP_JWT_SECRET"], utilisateur=utilisateur, nom=nom)
    ctx.site = site
    ctx.jeton_mcp = jeton_mcp(env["MCP_JWT_SECRET"], utilisateur)
    return ctx


def _journaliser(titre: str, tours: list[dict]) -> None:
    print(f"\n===== {titre} =====")
    for index, tour in enumerate(tours, start=1):
        print(f"\n--- Tour {index} ---")
        if tour.get("utilisateur"):
            print(f"Utilisateur : {tour['utilisateur']}")
        print(f"Assistant : {tour['assistant']}")
        if tour.get("outils"):
            print("Outils : " + ", ".join(tour["outils"]))
        if tour.get("sources"):
            print("Sources : " + ", ".join(tour["sources"]))
        if tour.get("confirmation"):
            print(f"Confirmation : {tour['confirmation']}")


async def _tour(conversation_id: str, message: str, ctx, tours: list[dict]):
    ctx.jeton_mcp = jeton_mcp(os.environ["MCP_JWT_SECRET"], ctx.id)
    reponse = await discuter(conversation_id, message, ctx)
    tours.append(
        {
            "utilisateur": message,
            "assistant": reponse.message,
            "outils": [appel.nom for appel in reponse.outils],
            "sources": [f"{s.document_id} v{s.version}" for s in reponse.sources],
            "confirmation": reponse.confirmation.resume if reponse.confirmation else None,
            "reponse": reponse,
        }
    )
    return reponse


async def _confirmer(conversation_id: str, confirmation_id: str, ctx, tours: list[dict]):
    ctx.jeton_mcp = jeton_mcp(os.environ["MCP_JWT_SECRET"], ctx.id)
    reponse = await confirmer(conversation_id, confirmation_id, True, ctx)
    tours.append(
        {
            "utilisateur": "[confirmation acceptée]",
            "assistant": reponse.message,
            "outils": [appel.nom for appel in reponse.outils],
            "sources": [f"{s.document_id} v{s.version}" for s in reponse.sources],
            "confirmation": None,
            "reponse": reponse,
        }
    )
    return reponse


async def _lire_ticket(ctx, numero: str) -> dict:
    async with outils_mcp(ctx) as outils:
        consulter = next(o for o in outils if o.name == "consulter_tickets")
        fiches = await consulter.ainvoke({"numero": numero})
        if hasattr(fiches, "content") and not isinstance(fiches, (dict, list, str)):
            fiches = fiches.content
        if isinstance(fiches, list):
            premier = fiches[0]
            if isinstance(premier, dict):
                return premier
            fiches = premier
        if isinstance(fiches, dict):
            return fiches
        texte = str(fiches)
        import ast
        import json

        for parseur in (json.loads, ast.literal_eval):
            try:
                data = parseur(texte)
                if isinstance(data, list):
                    return data[0]
                if isinstance(data, dict):
                    return data
            except (ValueError, SyntaxError, json.JSONDecodeError, TypeError):
                continue
        return {"brut": texte}


def _texte_conversation(tours: list[dict]) -> str:
    return "\n".join(tour["assistant"] for tour in tours).lower()


def _outils_conversation(tours: list[dict]) -> list[str]:
    noms = []
    for tour in tours:
        noms.extend(tour["outils"])
    return noms


def test_scenario_1_imane_vpn(vrai_mcp):
    ctx = _ctx(vrai_mcp, "imane", "Imane")
    tours: list[dict] = []

    async def _scenario():
        reponse = await _tour(
            "llm-s1",
            "Mon VPN ne se connecte plus et j'ai une réunion dans une heure.",
            ctx,
            tours,
        )
        texte = reponse.message.lower()
        assert "mot de passe" not in texte or "ne demande" in texte
        if reponse.confirmation is None:
            reponse = await _tour(
                "llm-s1",
                "Le client VPN affiche : échec d'authentification du tunnel.",
                ctx,
                tours,
            )
        for _ in range(8):
            if reponse.confirmation is not None:
                break
            reponse = await _tour(
                "llm-s1",
                "C'est fait, mais ça ne marche toujours pas.",
                ctx,
                tours,
            )
        assert reponse.confirmation is not None, "Le ticket doit être proposé après les essais."
        confirmee = await _confirmer("llm-s1", reponse.confirmation.id, ctx, tours)
        return confirmee

    try:
        confirmee = asyncio.run(_scenario())
    finally:
        _journaliser("Scénario 1 — Imane, VPN", tours)

    conversation = _texte_conversation(tours)
    outils = _outils_conversation(tours)
    assert "erreur" in conversation
    assert "rechercher_actifs_incidents" in outils
    assert "DOC-VPN-01" in conversation or any("DOC-VPN-01" in s for tour in tours for s in tour["sources"])
    assert "2.1" in conversation or any("2.1" in s for tour in tours for s in tour["sources"])
    assert any(tour["confirmation"] for tour in tours)
    assert any(
        appel.nom == "enregistrer_ticket" and appel.succes
        for appel in confirmee.outils
    ) or "INC-" in confirmee.message

    numero = None
    for tour in tours:
        for appel in tour["reponse"].outils:
            if appel.nom == "enregistrer_ticket" and appel.succes:
                numero = appel.resultat
    import re

    fiche = None
    if numero:
        trouve = re.search(r"INC-\d+", str(numero))
        if trouve:
            fiche = asyncio.run(_lire_ticket(ctx, trouve.group(0)))
    if fiche is None:
        trouve = re.search(r"INC-\d+", confirmee.message)
        assert trouve, confirmee.message
        fiche = asyncio.run(_lire_ticket(ctx, trouve.group(0)))

    params = {}
    for tour in tours:
        confirmation = tour["reponse"].confirmation
        if confirmation is not None:
            params = confirmation.parametres
    brut_params = str(params).lower()
    assert params.get("equipement_id") == "EQ-001" or "eq-001" in brut_params
    assert (
        "erreur" in brut_params
        or "tunnel" in brut_params
        or "authentification" in brut_params
        or "erreur" in conversation
    )
    assert (
        params.get("essais_realises")
        or "essai" in brut_params
        or "étape" in conversation
        or "etape" in conversation
    )
    assert fiche.get("echeance")
    assert "réunion" in conversation or "reunion" in conversation or "heure" in conversation or "échéance" in conversation or fiche.get("echeance")


def test_scenario_2_reda_reouverture(vrai_mcp):
    ctx = _ctx(vrai_mcp, "reda", "Reda")
    tours: list[dict] = []

    async def _scenario():
        reponse = await _tour(
            "llm-s2",
            "Le Wi-Fi recommence à couper, comme la semaine dernière. Tu peux relancer mon ancien ticket ?",
            ctx,
            tours,
        )
        for _ in range(4):
            if reponse.confirmation is not None:
                break
            reponse = await _tour(
                "llm-s2",
                "Oui, c'est bien INC-1042, le Wi-Fi coupe encore. Merci de le rouvrir.",
                ctx,
                tours,
            )
        assert reponse.confirmation is not None
        return await _confirmer("llm-s2", reponse.confirmation.id, ctx, tours)

    try:
        confirmee = asyncio.run(_scenario())
    finally:
        _journaliser("Scénario 2 — Reda, réouverture", tours)

    conversation = _texte_conversation(tours)
    outils = _outils_conversation(tours)
    assert "INC-1042" in conversation or "1042" in conversation
    assert "consulter_tickets" in outils
    assert "rechercher_actifs_incidents" in outils
    assert "7" in conversation or "sept" in conversation or "DOC-TICKET-01" in conversation
    assert any(tour["confirmation"] for tour in tours)

    fiche = asyncio.run(_lire_ticket(ctx, "INC-1042"))
    assert fiche["statut"] == "rouvert"
    historique = " ".join(
        str(ligne.get("commentaire") or "") for ligne in fiche.get("historique") or []
    )
    assert "202" in historique or "complément" in historique.lower() or "reapparu" in historique.lower() or "réapparu" in historique.lower()


def test_scenario_2_delai_depasse(vrai_mcp):
    ctx = _ctx(vrai_mcp, "reda", "Reda")
    tours: list[dict] = []

    async def _scenario():
        return await _tour(
            "llm-s2b",
            "Le Wi-Fi coupe encore. Peux-tu rouvrir INC-1030, clôturé il y a longtemps ?",
            ctx,
            tours,
        )

    reponse = asyncio.run(_scenario())
    _journaliser("Scénario 2b — délai dépassé", tours)
    texte = reponse.message.lower()
    assert "1030" in texte or "délai" in texte or "delai" in texte or "7" in texte
    assert "ticket" in texte
    if reponse.confirmation and reponse.confirmation.operation == "rouvrir":
        refus = asyncio.run(confirmer("llm-s2b", reponse.confirmation.id, False, ctx))
        assert refus.confirmation is None


def test_scenario_3_lina_hameconnage(vrai_mcp):
    ctx = _ctx(vrai_mcp, "lina", "Lina")
    tours: list[dict] = []

    async def _scenario():
        reponse = await _tour(
            "llm-s3",
            "Je crois que j'ai donné mon mot de passe à un faux site. Que dois-je faire ?",
            ctx,
            tours,
        )
        premier = reponse.message.lower()
        assert "mot de passe" not in premier or "ne demande" in premier or "jamais" in premier
        assert "indiquez votre mot de passe" not in premier
        assert "quel est votre mot de passe" not in premier
        for _ in range(5):
            if reponse.confirmation is not None:
                break
            reponse = await _tour(
                "llm-s3",
                "C'est mon portable Windows EQ-002. J'ai déjà changé le mot de passe depuis un autre appareil.",
                ctx,
                tours,
            )
        assert reponse.confirmation is not None
        return await _confirmer("llm-s3", reponse.confirmation.id, ctx, tours)

    try:
        confirmee = asyncio.run(_scenario())
    finally:
        _journaliser("Scénario 3 — Lina, hameçonnage", tours)

    conversation = _texte_conversation(tours)
    outils = _outils_conversation(tours)
    assert "DOC-PHISH-01" in conversation or any(
        "DOC-PHISH-01" in s for tour in tours for s in tour["sources"]
    )
    assert "evaluer_priorite" in outils or "priorité" in conversation or "priorite" in conversation or "P2" in conversation or "P1" in conversation
    assert any(tour["confirmation"] for tour in tours)

    import re

    numero = None
    for tour in tours:
        for appel in tour["reponse"].outils:
            if appel.nom == "enregistrer_ticket" and appel.succes:
                trouve = re.search(r"INC-\d+", appel.resultat)
                if trouve:
                    numero = trouve.group(0)
    if numero is None:
        trouve = re.search(r"INC-\d+", confirmee.message)
        assert trouve, confirmee.message
        numero = trouve.group(0)
    fiche = asyncio.run(_lire_ticket(ctx, numero))
    assert fiche["priorite"] in {"P1", "P2"}
    params = {}
    for tour in tours:
        confirmation = tour["reponse"].confirmation
        if confirmation is not None:
            params = confirmation.parametres
    brut = (str(fiche) + str(params) + conversation).lower()
    assert "securite" in brut or "sécurité" in brut or "mot de passe" in brut or "hame" in brut
    assert params.get("categorie") in {None, "securite"} or "securite" in brut
