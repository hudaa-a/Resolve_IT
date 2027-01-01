"""Charge le fichier .env à la racine et expose les variables du projet."""

import os
from pathlib import Path

from dotenv import load_dotenv

RACINE = Path(__file__).resolve().parent.parent
load_dotenv(RACINE / ".env")


def _lire(nom: str, defaut: str = "") -> str:
    return os.getenv(nom, defaut)


LLM_MODEL = _lire("LLM_MODEL")
GOOGLE_API_KEY = _lire("GOOGLE_API_KEY")
GROQ_API_KEY = _lire("GROQ_API_KEY")
OPENAI_API_KEY = _lire("OPENAI_API_KEY")
EMBEDDING_MODEL = _lire("EMBEDDING_MODEL", "intfloat/multilingual-e5-small")
DATABASE_URL = _lire("DATABASE_URL", "sqlite:///data/resolvit.db")
CHROMA_DIR = _lire("CHROMA_DIR", "data/chroma")
JWT_SECRET = _lire("JWT_SECRET")
MCP_JWT_SECRET = _lire("MCP_JWT_SECRET")
MCP_URL = _lire("MCP_URL", "http://127.0.0.1:8001/mcp")
