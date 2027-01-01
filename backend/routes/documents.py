"""Routes documents : liste, import, modification et réindexation."""

from fastapi import APIRouter, Depends, File, Form, UploadFile
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.auth import utilisateur_courant
from core.base import get_session
from core.modeles import Document, Utilisateur
from core.services.documents import (
    creer_document,
    lister_documents,
    modifier_document,
    reindexer_document,
)

router = APIRouter()


class ModificationDocument(BaseModel):
    titre: str | None = None
    type: str | None = None
    categorie: str | None = None
    systeme: str | None = None
    version: str | None = None
    statut: str | None = None


def _public(document: Document) -> dict:
    return {
        "id": document.id,
        "titre": document.titre,
        "type": document.type,
        "categorie": document.categorie,
        "systeme": document.systeme.value,
        "version": document.version,
        "statut": document.statut.value,
        "format": document.format,
    }


@router.get("/documents")
def get_documents(
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> list[dict]:
    return [_public(document) for document in lister_documents(session, utilisateur)]


@router.post("/documents")
def post_document(
    fichier: UploadFile = File(...),
    document_id: str = Form(...),
    titre: str = Form(...),
    type: str = Form(...),
    categorie: str = Form(...),
    systeme: str = Form(...),
    version: str = Form(...),
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    contenu = fichier.file.read()
    document = creer_document(
        session,
        utilisateur,
        document_id=document_id,
        titre=titre,
        type_document=type,
        categorie=categorie,
        systeme=systeme,
        version=version,
        nom_fichier=fichier.filename or "",
        contenu=contenu,
    )
    return _public(document)


@router.patch("/documents/{document_id}")
def patch_document(
    document_id: str,
    modification: ModificationDocument,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    document = modifier_document(
        session,
        utilisateur,
        document_id,
        titre=modification.titre,
        type_document=modification.type,
        categorie=modification.categorie,
        systeme=modification.systeme,
        version=modification.version,
        statut=modification.statut,
    )
    return _public(document)


@router.post("/documents/{document_id}/reindexer")
def post_reindexer(
    document_id: str,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    document = reindexer_document(session, utilisateur, document_id)
    return _public(document)
