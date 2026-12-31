"""Indexation Chroma. Réponses factices tant que l'index n'est pas branché."""

from pathlib import Path

from ai.schemas import MetaDocument


def indexer_document(chemin: Path, meta: MetaDocument) -> int:
    return 0


def retirer_document(document_id: str) -> None:
    return None
