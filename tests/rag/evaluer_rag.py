"""Évaluation du RAG sans modèle de langage. python -m tests.rag.evaluer_rag"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from ai.rag import recherche
from ai.rag.index import indexer_document
from ai.schemas import MetaDocument
from core.config import RACINE

FICHIER_EVAL = Path(__file__).resolve().parent / "evaluation.json"
MANIFESTE = RACINE / "data" / "corpus" / "manifest.json"
SEUILS_COMPARES = (0.84, 0.86)


def _meta(item: dict) -> MetaDocument:
    return MetaDocument(
        document_id=item["document_id"],
        titre=item["titre"],
        type=item["type"],
        categorie=item["categorie"],
        systeme=item["systeme"],
        version=item["version"],
        statut=item["statut"],
    )


def indexer_corpus_actif() -> None:
    manifeste = json.loads(MANIFESTE.read_text(encoding="utf-8"))
    for item in manifeste["documents"]:
        if item["statut"] == "actif":
            indexer_document(RACINE / item["chemin"], _meta(item))


def documents_ordonnes(passages) -> list[str]:
    ids: list[str] = []
    for passage in passages:
        if passage.document_id not in ids:
            ids.append(passage.document_id)
    return ids


def charger_evaluation() -> dict:
    return json.loads(FICHIER_EVAL.read_text(encoding="utf-8"))


def evaluer(seuil: float, k: int = 4) -> dict:
    jeu = charger_evaluation()
    ancien = recherche.SEUIL_SIMILARITE
    recherche.SEUIL_SIMILARITE = seuil
    try:
        details_corpus = []
        hit1 = 0
        hit3 = 0
        for item in jeu["questions_corpus"]:
            passages = recherche.rechercher(
                item["question"], systeme=item.get("systeme"), k=k
            )
            docs = documents_ordonnes(passages)
            premier = bool(docs) and docs[0] == item["document_attendu"]
            dans_trois = item["document_attendu"] in docs[:3]
            hit1 += int(premier)
            hit3 += int(dans_trois)
            details_corpus.append(
                {
                    "id": item["id"],
                    "question": item["question"],
                    "document_attendu": item["document_attendu"],
                    "documents": docs,
                    "hit1": premier,
                    "hit3": dans_trois,
                }
            )

        details_hors = []
        refus = 0
        for item in jeu["questions_hors_corpus"]:
            passages = recherche.rechercher(item["question"], k=k)
            correct = passages == []
            refus += int(correct)
            details_hors.append(
                {
                    "id": item["id"],
                    "question": item["question"],
                    "documents": documents_ordonnes(passages),
                    "refus_correct": correct,
                }
            )
    finally:
        recherche.SEUIL_SIMILARITE = ancien

    n_corpus = len(jeu["questions_corpus"])
    n_hors = len(jeu["questions_hors_corpus"])
    return {
        "seuil": seuil,
        "k": k,
        "n_corpus": n_corpus,
        "n_hors_corpus": n_hors,
        "hit1": hit1,
        "hit3": hit3,
        "refus_hors_corpus": refus,
        "taux_hit1": round(hit1 / n_corpus, 4) if n_corpus else 0,
        "taux_hit3": round(hit3 / n_corpus, 4) if n_corpus else 0,
        "taux_refus": round(refus / n_hors, 4) if n_hors else 0,
        "details_corpus": details_corpus,
        "details_hors_corpus": details_hors,
    }


def comparer_seuils(seuils: tuple[float, ...] = SEUILS_COMPARES) -> dict:
    resultats = [evaluer(seuil) for seuil in seuils]
    meilleur = max(
        resultats,
        key=lambda r: (r["hit1"], r["hit3"], r["refus_hors_corpus"], r["seuil"]),
    )
    return {"resultats": resultats, "meilleur_seuil": meilleur["seuil"]}


def main() -> None:
    dossier = tempfile.mkdtemp(prefix="chroma_eval_rag_")
    os.environ["CHROMA_DIR"] = dossier
    indexer_corpus_actif()
    comparaison = comparer_seuils()
    print(json.dumps(comparaison, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
