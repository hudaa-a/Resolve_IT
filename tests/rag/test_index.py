"""Réindexer remplace les fragments, init_index n'inscrit pas de doublon."""

import json

from sqlalchemy import func, select

from ai.rag.index import collection, indexer_document
from ai.schemas import MetaDocument
from core.base import SessionLocal
from core.modeles import Document
from core.services.documents import enregistrer_documents
from scripts.init_index import initialiser
from core.config import RACINE


def test_reindexer_remplace_les_anciens_fragments():
    meta = MetaDocument(
        document_id="DOC-TEST-01",
        titre="Document de test",
        type="faq",
        categorie="generale",
        systeme="tous",
        version="1.0",
        statut="actif",
    )
    chemin = RACINE / "data" / "corpus" / "DOC-FAQ-01.txt"
    premier = indexer_document(chemin, meta)
    second = indexer_document(chemin, meta)
    assert premier == second
    ids = collection().get(where={"document_id": "DOC-TEST-01"})["ids"]
    assert len(ids) == second


def test_init_index_relancable_sans_doublon():
    initialiser()
    with SessionLocal() as session:
        premier = session.scalar(select(func.count()).select_from(Document))
    initialiser()
    with SessionLocal() as session:
        second = session.scalar(select(func.count()).select_from(Document))
    manifeste = json.loads((RACINE / "data" / "corpus" / "manifest.json").read_text(encoding="utf-8"))
    assert premier == 15
    assert second == 15
    assert len(manifeste["documents"]) == 15
    enregistrer_documents(manifeste["documents"])
    with SessionLocal() as session:
        assert session.scalar(select(func.count()).select_from(Document)) == 15
