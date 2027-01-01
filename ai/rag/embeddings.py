"""Embeddings locaux e5 : préfixes query: et passage: obligatoires."""

from __future__ import annotations

from sentence_transformers import SentenceTransformer

from core.config import EMBEDDING_MODEL

_modele: SentenceTransformer | None = None


def _charger() -> SentenceTransformer:
    global _modele
    if _modele is None:
        _modele = SentenceTransformer(EMBEDDING_MODEL)
    return _modele


def encoder_passages(textes: list[str]) -> list[list[float]]:
    prefixes = [f"passage: {texte}" for texte in textes]
    vecteurs = _charger().encode(prefixes, normalize_embeddings=True)
    return [vecteur.tolist() for vecteur in vecteurs]


def encoder_question(question: str) -> list[float]:
    vecteur = _charger().encode([f"query: {question}"], normalize_embeddings=True)[0]
    return vecteur.tolist()
