"""Indexation Chroma persistante. Réindexer remplace les anciens fragments."""

from __future__ import annotations

import os
from pathlib import Path

import chromadb

from ai.rag.decoupage import decouper
from ai.rag.embeddings import encoder_passages
from ai.rag.extraction import extraire
from ai.schemas import MetaDocument
from core.config import CHROMA_DIR, RACINE

NOM_COLLECTION = "resolvit_corpus"


def dossier_chroma() -> Path:
    brut = os.getenv("CHROMA_DIR", CHROMA_DIR)
    chemin = Path(brut)
    if not chemin.is_absolute():
        chemin = RACINE / chemin
    chemin.mkdir(parents=True, exist_ok=True)
    return chemin


def collection():
    client = chromadb.PersistentClient(path=str(dossier_chroma()))
    return client.get_or_create_collection(
        name=NOM_COLLECTION,
        embedding_function=None,
        configuration={"hnsw": {"space": "cosine"}},
    )


def indexer_document(chemin: Path, meta: MetaDocument) -> int:
    texte = extraire(Path(chemin))
    fragments = decouper(texte, meta.type)
    col = collection()
    retirer_document(meta.document_id)
    if not fragments:
        return 0

    contenus = [fragment["contenu"] for fragment in fragments]
    textes_indexes = [f"{meta.titre}. {contenu}" for contenu in contenus]
    ids = [f"{meta.document_id}:{index}" for index in range(len(fragments))]
    metadonnees = []
    for fragment in fragments:
        metadonnees.append(
            {
                "document_id": meta.document_id,
                "titre": meta.titre,
                "type": meta.type,
                "categorie": meta.categorie,
                "systeme": meta.systeme,
                "version": meta.version,
                "statut": meta.statut,
                "numero_etape": fragment["numero_etape"] or 0,
                "etape": fragment["etape"] or "",
            }
        )
    col.add(
        ids=ids,
        documents=contenus,
        metadatas=metadonnees,
        embeddings=encoder_passages(textes_indexes),
    )
    return len(fragments)


def retirer_document(document_id: str) -> None:
    col = collection()
    existants = col.get(where={"document_id": document_id})
    if existants["ids"]:
        col.delete(ids=existants["ids"])
