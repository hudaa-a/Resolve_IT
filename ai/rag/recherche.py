"""Recherche dans l'index. Réponse factice : liste vide si rien n'est indexé."""

from ai.schemas import Source


class Passage(Source):
    contenu: str
    numero_etape: int | None
    score: float


def rechercher(question: str, systeme: str | None = None, k: int = 4) -> list[Passage]:
    return []
