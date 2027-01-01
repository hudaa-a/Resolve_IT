"""Enregistre les documents du manifeste dans la base, sans doublon."""

from sqlalchemy import select

from core.base import Base, SessionLocal, engine
from core.modeles import Document, StatutDocument, Systeme


def enregistrer_documents(documents: list[dict]) -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        for item in documents:
            document = session.get(Document, item["document_id"])
            if document is None:
                document = Document(id=item["document_id"])
                session.add(document)
            document.titre = item["titre"]
            document.type = item["type"]
            document.categorie = item["categorie"]
            document.systeme = Systeme(item["systeme"])
            document.version = item["version"]
            document.statut = StatutDocument(item["statut"])
            document.format = item["format"]
            document.chemin = item["chemin"]
        session.commit()


def compter_documents() -> int:
    with SessionLocal() as session:
        return len(session.scalars(select(Document.id)).all())
