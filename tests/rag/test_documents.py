"""Import de documents : recherche, droits, fichier interdit, obsolète absent."""

from io import BytesIO

from fastapi.testclient import TestClient
from sqlalchemy import select

from ai.rag.index import collection
from ai.rag.recherche import rechercher
from backend.main import app
from core.base import SessionLocal
from core.modeles import Document, StatutDocument
from scripts.init_db import initialiser
from scripts.init_index import initialiser as initialiser_index

client = TestClient(app)

TEXTE_IMPORT = """Guide de remplacement du badge RFID Helios

## Remplacer le badge du parking souterrain Helios

Présentez-vous à l'accueil Helios avec une pièce d'identité.
Le gardien remet un badge RFID temporaire numéroté HELIOS-RFID.
Conservez ce badge jusqu'à la restitution en fin de journée.
"""

QUESTION_IMPORT = "Comment remplacer le badge RFID du parking souterrain Helios ?"


def setup_module() -> None:
    initialiser(reset=True)
    initialiser_index()


def teardown_module() -> None:
    with SessionLocal() as session:
        extras = session.scalars(
            select(Document).where(Document.id.like("DOC-IMPTEST-%"))
        ).all()
        for document in extras:
            session.delete(document)
        session.commit()


def _jeton(identifiant: str) -> str:
    login = client.post(
        "/api/auth/login",
        json={"identifiant": identifiant, "mot_de_passe": "ResolvIT-demo"},
    )
    assert login.status_code == 200, login.text
    return login.json()["jeton"]


def _entetes(identifiant: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {_jeton(identifiant)}"}


def _importer(
    identifiant_compte: str,
    document_id: str,
    nom_fichier: str,
    contenu: bytes,
    type_mime: str = "text/plain",
):
    return client.post(
        "/api/documents",
        headers=_entetes(identifiant_compte),
        data={
            "document_id": document_id,
            "titre": "Remplacer le badge RFID Helios",
            "type": "guide",
            "categorie": "securite",
            "systeme": "tous",
            "version": "1.0",
        },
        files={"fichier": (nom_fichier, BytesIO(contenu), type_mime)},
    )


def test_import_puis_recherche_trouve_le_document():
    reponse = _importer(
        "admin",
        "DOC-IMPTEST-01",
        "badge-helios.txt",
        TEXTE_IMPORT.encode("utf-8"),
    )
    assert reponse.status_code == 200, reponse.text
    corps = reponse.json()
    assert corps["id"] == "DOC-IMPTEST-01"
    assert corps["statut"] == "actif"
    assert corps["format"] == "txt"

    with SessionLocal() as session:
        document = session.get(Document, "DOC-IMPTEST-01")
        assert document is not None
        assert document.chemin is not None
        assert "badge-helios" not in document.chemin
        assert document.chemin.endswith("DOC-IMPTEST-01.txt")

    resultats = rechercher(QUESTION_IMPORT)
    assert any(passage.document_id == "DOC-IMPTEST-01" for passage in resultats)


def test_technicien_ne_peut_pas_publier():
    reponse = _importer(
        "amal",
        "DOC-IMPTEST-02",
        "proposition.txt",
        TEXTE_IMPORT.encode("utf-8"),
    )
    assert reponse.status_code == 200, reponse.text
    assert reponse.json()["statut"] == "propose"

    publication = client.patch(
        "/api/documents/DOC-IMPTEST-02",
        headers=_entetes("amal"),
        json={"statut": "actif"},
    )
    assert publication.status_code == 401
    assert publication.json()["code"] == "ACCES_REFUSE"

    with SessionLocal() as session:
        document = session.get(Document, "DOC-IMPTEST-02")
        assert document is not None
        assert document.statut == StatutDocument.propose

    ids = collection().get(where={"document_id": "DOC-IMPTEST-02"})["ids"]
    assert ids == []


def test_fichier_interdit():
    reponse = _importer(
        "admin",
        "DOC-IMPTEST-03",
        "virus.exe",
        b"MZ executable",
        "application/octet-stream",
    )
    assert reponse.status_code == 400
    assert reponse.json()["code"] == "DONNEES_INVALIDES"
    with SessionLocal() as session:
        assert session.get(Document, "DOC-IMPTEST-03") is None


def test_document_obsolete_absent():
    reponse = _importer(
        "admin",
        "DOC-IMPTEST-04",
        "badge-obsolete.txt",
        TEXTE_IMPORT.encode("utf-8"),
    )
    assert reponse.status_code == 200, reponse.text
    avant = rechercher(QUESTION_IMPORT)
    assert any(passage.document_id == "DOC-IMPTEST-04" for passage in avant)

    retrait = client.patch(
        "/api/documents/DOC-IMPTEST-04",
        headers=_entetes("admin"),
        json={"statut": "obsolete"},
    )
    assert retrait.status_code == 200, retrait.text
    assert retrait.json()["statut"] == "obsolete"

    apres = rechercher(QUESTION_IMPORT)
    assert all(passage.document_id != "DOC-IMPTEST-04" for passage in apres)
    ids = collection().get(where={"document_id": "DOC-IMPTEST-04"})["ids"]
    assert ids == []
