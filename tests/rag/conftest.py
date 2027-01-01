"""Index RAG isolé pour les tests, sans toucher data/chroma."""

import os

import pytest


@pytest.fixture(scope="session", autouse=True)
def chroma_tests(tmp_path_factory):
    dossier = tmp_path_factory.mktemp("chroma_rag")
    os.environ["CHROMA_DIR"] = str(dossier)
    return dossier
