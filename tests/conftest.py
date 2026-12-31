"""Secrets de test et base SQLite isolée, jamais utilisés en production."""

import os
from pathlib import Path

RACINE_TESTS = Path(__file__).resolve().parent
BASE_TEST = RACINE_TESTS / "_test_resolvit.db"

os.environ.setdefault("MCP_JWT_SECRET", "test-secret-resolvit-mcp-32chars!")
os.environ.setdefault("JWT_SECRET", "test-secret-resolvit-jwt-32chars!!")
os.environ["DATABASE_URL"] = f"sqlite:///{BASE_TEST.as_posix()}"
