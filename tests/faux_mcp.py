"""Faux serveur MCP : quatre outils, réponses fixes, jeton vérifié.

Lancer : python -m tests.faux_mcp
"""

import os
from typing import Literal

from dotenv import load_dotenv
from fastmcp import FastMCP
from fastmcp.server.auth.providers.jwt import JWTVerifier
from fastmcp.server.dependencies import get_access_token

from core.config import RACINE

load_dotenv(RACINE / ".env")

_secret = os.getenv("MCP_JWT_SECRET", "")
if len(_secret) < 32:
    raise RuntimeError("MCP_JWT_SECRET doit contenir au moins 32 caractères.")

mcp = FastMCP(
    "resolvit-faux-mcp",
    auth=JWTVerifier(
        public_key=_secret,
        algorithm="HS256",
        issuer="resolvit-backend",
        audience="resolvit-mcp",
    ),
)


def _identite() -> tuple[str, str]:
    jeton = get_access_token()
    return jeton.claims["sub"], jeton.claims["role"]


@mcp.tool(annotations={"readOnlyHint": True})
def rechercher_actifs_incidents(
    objet: Literal["equipement", "service", "incident"],
    site: str | None = None,
    etat: str | None = None,
    periode_jours: int | None = None,
    texte: str | None = None,
) -> list[dict]:
    """Liste factice d'équipements, services ou incidents."""
    _identite()
    return [
        {
            "identifiant": "EQ-012",
            "nom": "Portable Windows",
            "etat": etat or "operationnel",
            "site": site or "Casablanca",
            "incident_associe": None,
        }
    ]


@mcp.tool(annotations={"readOnlyHint": True})
def consulter_tickets(
    numero: str | None = None,
    statut: str | None = None,
    categorie: str | None = None,
    periode_jours: int | None = None,
) -> list[dict]:
    """Liste factice de tickets."""
    _identite()
    return [
        {
            "numero": numero or "INC-1021",
            "titre": "VPN inaccessible",
            "priorite": "P3",
            "statut": statut or "ouvert",
            "technicien": None,
            "echeance": "24 h",
            "historique": [],
        }
    ]


@mcp.tool(annotations={"readOnlyHint": True})
def evaluer_priorite(
    impact: int,
    urgence: int,
    service_id: str | None = None,
    categorie: str | None = None,
) -> dict:
    """Priorité factice, sans appliquer la matrice réelle."""
    _identite()
    return {
        "priorite": "P3",
        "echeance": "24 h",
        "explication": "Réponse fixe du faux serveur MCP.",
    }


@mcp.tool(annotations={"readOnlyHint": False})
def enregistrer_ticket(
    operation: Literal[
        "creer",
        "completer",
        "cloturer",
        "rouvrir",
        "signaler_incident",
        "modifier_priorite",
        "reaffecter",
    ],
    numero: str | None = None,
    titre: str | None = None,
    description: str | None = None,
    categorie: str | None = None,
    impact: int | None = None,
    urgence: int | None = None,
    priorite: str | None = None,
    equipement_id: str | None = None,
    service_id: str | None = None,
    symptomes: str | None = None,
    essais_realises: str | None = None,
    commentaire: str | None = None,
    technicien_id: str | None = None,
    incident_id: str | None = None,
) -> dict:
    """Écriture factice : ne touche aucune base."""
    _identite()
    return {
        "numero": numero or "INC-1046",
        "statut": "ouvert",
        "priorite": "P3",
        "echeance": "24 h",
        "message": f"Opération factice « {operation} » acceptée.",
    }


if __name__ == "__main__":
    port = int(os.getenv("FAUX_MCP_PORT", "8001"))
    mcp.run(transport="http", host="127.0.0.1", port=port)
