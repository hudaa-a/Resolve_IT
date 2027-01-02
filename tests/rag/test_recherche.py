"""Recherche RAG : VPN Windows, obsolète absent, hors sujet vide, étapes ordonnées."""

import json

import pytest

from ai.rag.decoupage import decouper
from ai.rag.extraction import extraire
from ai.rag.index import indexer_document
from ai.rag.recherche import rechercher
from ai.schemas import MetaDocument
from core.config import RACINE

MANIFESTE = RACINE / "data" / "corpus" / "manifest.json"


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


@pytest.fixture(scope="module")
def index_corpus():
    manifeste = json.loads(MANIFESTE.read_text(encoding="utf-8"))
    for item in manifeste["documents"]:
        if item["statut"] == "actif":
            indexer_document(RACINE / item["chemin"], _meta(item))
    return manifeste


def test_rechercher_question_vide_renvoie_liste_vide():
    assert rechercher("   ") == []


def test_vpn_windows_renvoie_procedure_vpn_pas_charte(index_corpus):
    resultats = rechercher("Comment configurer le VPN sur Windows ?", systeme="windows")
    assert resultats
    assert any(p.document_id == "DOC-VPN-01" for p in resultats)
    assert all(p.document_id != "DOC-CHARTE-01" for p in resultats)
    assert all(p.document_id != "DOC-VPN-00" for p in resultats)


def test_version_obsolete_jamais_retournee(index_corpus):
    questions = [
        "Configurer le VPN sur Windows",
        "ancienne procédure PPTP Internet Explorer",
        "Client VPN Windows",
    ]
    for question in questions:
        resultats = rechercher(question, systeme="windows", k=6)
        assert all(p.document_id != "DOC-VPN-00" for p in resultats)
        assert all("PPTP" not in p.contenu for p in resultats)


def test_question_hors_sujet_renvoie_liste_vide(index_corpus):
    assert rechercher("Comment réparer la carte mère de mon poste ?") == []


def test_systeme_invalide_est_ignore(index_corpus):
    resultats = rechercher("Comment configurer le VPN sur Windows ?", systeme="VPN")
    assert resultats
    assert any(p.document_id == "DOC-VPN-01" for p in resultats)

    from ai.agent.outils import outil_recherche

    passages = []
    outil = outil_recherche(passages)
    texte = outil.invoke(
        {
            "question": "Comment configurer le VPN sur Windows ?",
            "systeme": "VPN",
        }
    )
    assert "DOC-VPN-01" in texte
    assert any(p.document_id == "DOC-VPN-01" for p in passages)


def test_ordre_des_etapes_conserve(index_corpus):
    resultats = rechercher(
        "Quelles sont les étapes pour connecter le VPN Windows ?",
        systeme="windows",
        k=4,
    )
    etapes = [
        p.numero_etape
        for p in resultats
        if p.document_id == "DOC-VPN-01" and p.numero_etape is not None
    ]
    assert etapes
    assert etapes == sorted(etapes)


def test_decoupage_procedure_ne_coupe_pas_une_etape():
    texte = extraire(RACINE / "data" / "corpus" / "DOC-VPN-01.pdf")
    fragments = decouper(texte, "procedure")
    etapes = [f for f in fragments if f["numero_etape"] is not None]
    assert [f["numero_etape"] for f in etapes] == [1, 2, 3, 4, 5, 6]
    etape2 = next(f for f in etapes if f["numero_etape"] == 2)
    assert "Attention :" in etape2["contenu"]
    assert "Étape 3" not in etape2["contenu"]
