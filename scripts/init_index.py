"""Indexe les documents actifs et inscrit le manifeste dans la base."""

from __future__ import annotations

import json

from ai.rag.index import indexer_document, retirer_document
from ai.schemas import MetaDocument
from core.config import RACINE
from core.services.documents import enregistrer_documents

FICHIER_MANIFESTE = RACINE / "data" / "corpus" / "manifest.json"


def initialiser() -> None:
    if not FICHIER_MANIFESTE.exists():
        raise FileNotFoundError(
            "Manifeste absent. Lancer d'abord : python -m scripts.generer_corpus"
        )
    manifeste = json.loads(FICHIER_MANIFESTE.read_text(encoding="utf-8"))
    documents = manifeste["documents"]
    enregistrer_documents(documents)

    for item in documents:
        if item["statut"] != "actif":
            retirer_document(item["document_id"])
            print(f"  {item['document_id']:12} retiré de l'index ({item['statut']})")
            continue
        meta = MetaDocument(
            document_id=item["document_id"],
            titre=item["titre"],
            type=item["type"],
            categorie=item["categorie"],
            systeme=item["systeme"],
            version=item["version"],
            statut=item["statut"],
        )
        nombre = indexer_document(RACINE / item["chemin"], meta)
        print(f"  {item['document_id']:12} {nombre} fragments")


def main() -> None:
    print("Création de l'index...")
    initialiser()
    print("Index prêt.")


if __name__ == "__main__":
    main()
