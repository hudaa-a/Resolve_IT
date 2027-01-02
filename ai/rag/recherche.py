"""Recherche dans l'index. Liste vide si rien n'est pertinent."""

from ai.rag.embeddings import encoder_question
from ai.rag.index import collection, dossier_chroma
from ai.schemas import Source

# Seuil calibré : questions couvertes >= 0.8652, hors sujet <= 0.8530.
SEUIL_SIMILARITE = 0.86
SYSTEMES_AUTORISES = frozenset({"windows", "macos", "linux", "tous"})


def normaliser_systeme(systeme: str | None) -> str | None:
    """Garde uniquement les systèmes du contrat. Toute autre valeur est ignorée."""
    if systeme is None:
        return None
    valeur = str(systeme).strip().lower()
    if not valeur or valeur not in SYSTEMES_AUTORISES:
        return None
    return valeur


class Passage(Source):
    contenu: str
    numero_etape: int | None
    score: float


def rechercher(question: str, systeme: str | None = None, k: int = 4) -> list[Passage]:
    if not question.strip():
        return []
    if not dossier_chroma().exists():
        return []

    col = collection()
    if col.count() == 0:
        return []

    resultat = col.query(
        query_embeddings=[encoder_question(question)],
        n_results=min(max(k * 3, k), col.count()),
        where=_filtre(systeme),
        include=["documents", "metadatas", "distances"],
    )
    passages = []
    for contenu, meta, distance in zip(
        resultat["documents"][0],
        resultat["metadatas"][0],
        resultat["distances"][0],
    ):
        score = 1 - float(distance)
        if score < SEUIL_SIMILARITE:
            continue
        passages.append(_passage(contenu, meta, score))
        if len(passages) >= k:
            break

    if not passages:
        return []
    return _completer_voisines(col, passages)


def _filtre(systeme: str | None) -> dict:
    systeme = normaliser_systeme(systeme)
    if not systeme:
        return {"statut": "actif"}
    return {
        "$and": [
            {"statut": "actif"},
            {"$or": [{"systeme": systeme}, {"systeme": "tous"}]},
        ]
    }


def _passage(contenu: str, meta: dict, score: float) -> Passage:
    numero = int(meta.get("numero_etape") or 0) or None
    etape = meta.get("etape") or None
    extrait = contenu.replace("\n", " ").strip()
    if len(extrait) > 240:
        extrait = extrait[:237] + "..."
    return Passage(
        document_id=meta["document_id"],
        titre=meta["titre"],
        version=meta["version"],
        etape=etape,
        extrait=extrait,
        contenu=contenu,
        numero_etape=numero,
        score=round(score, 4),
    )


def _completer_voisines(col, passages: list[Passage]) -> list[Passage]:
    connus = {(p.document_id, p.numero_etape) for p in passages}
    ajouts = []
    for passage in passages:
        if passage.numero_etape is None:
            continue
        for voisin in (passage.numero_etape - 1, passage.numero_etape + 1):
            if voisin < 1 or (passage.document_id, voisin) in connus:
                continue
            trouves = col.get(
                where={
                    "$and": [
                        {"document_id": passage.document_id},
                        {"numero_etape": voisin},
                    ]
                }
            )
            if not trouves["ids"]:
                continue
            ajouts.append(
                _passage(
                    trouves["documents"][0],
                    trouves["metadatas"][0],
                    passage.score,
                )
            )
            connus.add((passage.document_id, voisin))

    fusion = passages + ajouts
    ordre_docs = []
    for passage in fusion:
        if passage.document_id not in ordre_docs:
            ordre_docs.append(passage.document_id)

    resultat = []
    for document_id in ordre_docs:
        groupe = [p for p in fusion if p.document_id == document_id]
        groupe.sort(key=lambda p: (p.numero_etape is None, p.numero_etape or 0))
        resultat.extend(groupe)
    return resultat
