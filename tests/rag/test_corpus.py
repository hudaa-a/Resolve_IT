"""Le corpus généré reprend les 15 documents de la section 10."""

import json
from pathlib import Path

from scripts.generer_corpus import DOSSIER_CORPUS, DOSSIER_SOURCES, FICHIER_MANIFESTE, generer

IDENTIFIANTS = {
    "DOC-VPN-01",
    "DOC-VPN-02",
    "DOC-WIFI-01",
    "DOC-IMP-01",
    "DOC-MSG-01",
    "DOC-VPN-00",
    "DOC-POSTE-01",
    "DOC-LOG-01",
    "DOC-MDP-01",
    "DOC-PHISH-01",
    "DOC-CHARTE-01",
    "DOC-PRIO-01",
    "DOC-TICKET-01",
    "DOC-SAUV-01",
    "DOC-FAQ-01",
}


def test_quinze_sources_avec_entete():
    sources = sorted(DOSSIER_SOURCES.glob("DOC-*.md"))
    assert {chemin.stem for chemin in sources} == IDENTIFIANTS
    for chemin in sources:
        texte = chemin.read_text(encoding="utf-8")
        assert texte.startswith("---")
        assert "document_id:" in texte
        assert "carte mère" not in texte.lower()


def test_generation_produit_fichiers_et_manifeste():
    documents = generer()
    assert len(documents) == 15
    manifeste = json.loads(FICHIER_MANIFESTE.read_text(encoding="utf-8"))
    assert len(manifeste["documents"]) == 15
    for document in manifeste["documents"]:
        cible = DOSSIER_CORPUS / Path(document["chemin"]).name
        assert cible.exists()
        assert cible.stat().st_size > 0
    obsolete = next(d for d in documents if d["document_id"] == "DOC-VPN-00")
    assert obsolete["statut"] == "obsolete"
    actifs = [d for d in documents if d["statut"] == "actif"]
    assert len(actifs) == 14


def test_procedures_ont_etapes_et_fin():
    procedures = [
        "DOC-VPN-01",
        "DOC-VPN-02",
        "DOC-WIFI-01",
        "DOC-IMP-01",
        "DOC-MSG-01",
        "DOC-VPN-00",
    ]
    for document_id in procedures:
        texte = (DOSSIER_SOURCES / f"{document_id}.md").read_text(encoding="utf-8")
        assert "Étape 1 :" in texte
        assert "Si le problème persiste" in texte
        assert "Prérequis" in texte
    vpn_actif = (DOSSIER_SOURCES / "DOC-VPN-01.md").read_text(encoding="utf-8")
    vpn_obsolete = (DOSSIER_SOURCES / "DOC-VPN-00.md").read_text(encoding="utf-8")
    assert "Client VPN ResolvIT 5.1" in vpn_actif
    assert "PPTP" in vpn_obsolete
    assert "PPTP" not in vpn_actif


def test_matrice_reprend_les_valeurs_du_contrat():
    texte = (DOSSIER_SOURCES / "DOC-PRIO-01.md").read_text(encoding="utf-8")
    assert "P1" in texte and "4 h" in texte
    assert "P2" in texte and "8 h" in texte
    assert "P3" in texte and "24 h" in texte
    assert "P4" in texte and "72 h" in texte
    assert "securite" in texte and "P2" in texte
    ticket = (DOSSIER_SOURCES / "DOC-TICKET-01.md").read_text(encoding="utf-8")
    assert "7 jours" in ticket
