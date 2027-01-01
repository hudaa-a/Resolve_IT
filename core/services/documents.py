"""Documents : import, publication, indexation et retrait de l'index."""

from __future__ import annotations

import re
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai.schemas import MetaDocument
from core.config import RACINE
from core.erreurs import ErreurMetier
from core.modeles import (
    Categorie,
    Document,
    Role,
    StatutDocument,
    Systeme,
    Utilisateur,
)
from core.base import Base, SessionLocal, engine

EXTENSIONS_AUTORISEES = {".pdf", ".docx", ".txt"}
TAILLE_MAX_OCTETS = 5 * 1024 * 1024
DOSSIER_IMPORTS = RACINE / "data" / "corpus" / "imports"
TYPES_DOCUMENT = {"procedure", "guide", "politique", "reference", "faq"}
CATEGORIES_DOCUMENT = {membre.value for membre in Categorie} | {"generale"}
MOTIF_ID = re.compile(r"^DOC-[A-Z0-9]+(?:-[A-Z0-9]+)*$")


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


def _charger_utilisateur(session: Session, utilisateur: Utilisateur) -> Utilisateur:
    if utilisateur is None:
        raise ErreurMetier("ACCES_REFUSE")
    charge = session.get(Utilisateur, utilisateur.id)
    if charge is None:
        raise ErreurMetier("ACCES_REFUSE")
    return charge


def _exiger_gestion(utilisateur: Utilisateur) -> None:
    if utilisateur.role not in (Role.technicien, Role.administrateur):
        raise ErreurMetier("ACCES_REFUSE")


def _exiger_admin(utilisateur: Utilisateur) -> None:
    if utilisateur.role != Role.administrateur:
        raise ErreurMetier("ACCES_REFUSE")


def _texte(valeur: str | None, message: str) -> str:
    if valeur is None or not str(valeur).strip():
        raise ErreurMetier("DONNEES_INVALIDES", message)
    return str(valeur).strip()


def _identifiant(valeur: str) -> str:
    identifiant = _texte(valeur, "L'identifiant du document est obligatoire.").upper()
    if len(identifiant) > 32 or not MOTIF_ID.match(identifiant):
        raise ErreurMetier(
            "DONNEES_INVALIDES",
            "L'identifiant doit ressembler à DOC-VPN-01.",
        )
    return identifiant


def _type_document(valeur: str) -> str:
    type_document = _texte(valeur, "Le type du document est obligatoire.").lower()
    if type_document not in TYPES_DOCUMENT:
        raise ErreurMetier("DONNEES_INVALIDES", "Le type du document n'est pas valide.")
    return type_document


def _categorie(valeur: str) -> str:
    categorie = _texte(valeur, "La catégorie du document est obligatoire.").lower()
    if categorie not in CATEGORIES_DOCUMENT:
        raise ErreurMetier("DONNEES_INVALIDES", "La catégorie du document n'est pas valide.")
    return categorie


def _systeme(valeur: str) -> Systeme:
    try:
        return Systeme(_texte(valeur, "Le système du document est obligatoire.").lower())
    except ValueError as exc:
        raise ErreurMetier("DONNEES_INVALIDES", "Le système indiqué n'est pas valide.") from exc


def _statut(valeur: str) -> StatutDocument:
    try:
        return StatutDocument(_texte(valeur, "Le statut du document est obligatoire.").lower())
    except ValueError as exc:
        raise ErreurMetier("DONNEES_INVALIDES", "Le statut indiqué n'est pas valide.") from exc


def _extension(nom_fichier: str) -> str:
    suffixe = Path(nom_fichier or "").suffix.lower()
    if suffixe not in EXTENSIONS_AUTORISEES:
        raise ErreurMetier(
            "DONNEES_INVALIDES",
            "Seuls les fichiers PDF, DOCX et TXT sont acceptés.",
        )
    return suffixe


def _chemin_absolu(chemin: str | None) -> Path:
    if not chemin:
        raise ErreurMetier("DONNEES_INVALIDES", "Le fichier du document est introuvable.")
    relatif = Path(chemin)
    if relatif.is_absolute():
        return relatif
    return RACINE / relatif


def _meta(document: Document) -> MetaDocument:
    return MetaDocument(
        document_id=document.id,
        titre=document.titre,
        type=document.type,
        categorie=document.categorie,
        systeme=document.systeme.value,
        version=document.version,
        statut=document.statut.value,
    )


def _indexer(document: Document) -> None:
    from ai.rag.index import indexer_document, retirer_document

    chemin = _chemin_absolu(document.chemin)
    if not chemin.is_file():
        raise ErreurMetier("DONNEES_INVALIDES", "Le fichier du document est introuvable.")
    try:
        nombre = indexer_document(chemin, _meta(document))
    except ErreurMetier:
        raise
    except Exception as exc:
        raise ErreurMetier(
            "DONNEES_INVALIDES",
            "L'indexation du document a échoué.",
        ) from exc
    if nombre < 1:
        retirer_document(document.id)
        raise ErreurMetier(
            "DONNEES_INVALIDES",
            "Le document ne contient aucun texte indexable.",
        )


def _retirer_index(document_id: str) -> None:
    from ai.rag.index import retirer_document

    try:
        retirer_document(document_id)
    except Exception as exc:
        raise ErreurMetier(
            "DONNEES_INVALIDES",
            "Le retrait du document dans l'index a échoué.",
        ) from exc


def lister_documents(session: Session, utilisateur: Utilisateur) -> list[Document]:
    utilisateur = _charger_utilisateur(session, utilisateur)
    _exiger_gestion(utilisateur)
    return list(session.scalars(select(Document).order_by(Document.id)))


def creer_document(
    session: Session,
    utilisateur: Utilisateur,
    *,
    document_id: str,
    titre: str,
    type_document: str,
    categorie: str,
    systeme: str,
    version: str,
    nom_fichier: str,
    contenu: bytes,
) -> Document:
    utilisateur = _charger_utilisateur(session, utilisateur)
    _exiger_gestion(utilisateur)

    identifiant = _identifiant(document_id)
    titre = _texte(titre, "Le titre du document est obligatoire.")
    type_document = _type_document(type_document)
    categorie = _categorie(categorie)
    systeme_doc = _systeme(systeme)
    version = _texte(version, "La version du document est obligatoire.")
    if session.get(Document, identifiant) is not None:
        raise ErreurMetier("DONNEES_INVALIDES", "Un document porte déjà cet identifiant.")

    suffixe = _extension(nom_fichier)
    if not contenu:
        raise ErreurMetier("DONNEES_INVALIDES", "Le fichier envoyé est vide.")
    if len(contenu) > TAILLE_MAX_OCTETS:
        raise ErreurMetier(
            "DONNEES_INVALIDES",
            "Le fichier dépasse la taille maximale de 5 Mo.",
        )

    statut = (
        StatutDocument.actif
        if utilisateur.role == Role.administrateur
        else StatutDocument.propose
    )
    DOSSIER_IMPORTS.mkdir(parents=True, exist_ok=True)
    nom_stocke = f"{identifiant}{suffixe}"
    chemin_absolu = DOSSIER_IMPORTS / nom_stocke
    chemin_relatif = chemin_absolu.relative_to(RACINE).as_posix()
    chemin_absolu.write_bytes(contenu)

    document = Document(
        id=identifiant,
        titre=titre,
        type=type_document,
        categorie=categorie,
        systeme=systeme_doc,
        version=version,
        statut=statut,
        format=suffixe.lstrip("."),
        chemin=chemin_relatif,
        propose_par_id=utilisateur.id,
    )
    session.add(document)
    try:
        session.flush()
        if statut == StatutDocument.actif:
            _indexer(document)
        session.commit()
    except Exception:
        session.rollback()
        if chemin_absolu.exists():
            chemin_absolu.unlink()
        try:
            from ai.rag.index import retirer_document

            retirer_document(identifiant)
        except Exception:
            pass
        raise
    session.refresh(document)
    return document


def modifier_document(
    session: Session,
    utilisateur: Utilisateur,
    document_id: str,
    *,
    titre: str | None = None,
    type_document: str | None = None,
    categorie: str | None = None,
    systeme: str | None = None,
    version: str | None = None,
    statut: str | None = None,
) -> Document:
    utilisateur = _charger_utilisateur(session, utilisateur)
    _exiger_admin(utilisateur)

    document = session.get(Document, document_id)
    if document is None:
        raise ErreurMetier("DONNEES_INVALIDES", "Ce document est introuvable.")

    ancien_statut = document.statut
    if titre is not None:
        document.titre = _texte(titre, "Le titre du document est obligatoire.")
    if type_document is not None:
        document.type = _type_document(type_document)
    if categorie is not None:
        document.categorie = _categorie(categorie)
    if systeme is not None:
        document.systeme = _systeme(systeme)
    if version is not None:
        document.version = _texte(version, "La version du document est obligatoire.")
    if statut is not None:
        document.statut = _statut(statut)

    try:
        if document.statut == StatutDocument.actif:
            _indexer(document)
        elif ancien_statut == StatutDocument.actif:
            _retirer_index(document.id)
        session.commit()
    except Exception:
        session.rollback()
        actuel = session.get(Document, document_id)
        if actuel is not None and actuel.statut == StatutDocument.actif:
            try:
                _indexer(actuel)
            except Exception:
                pass
        elif actuel is not None:
            try:
                from ai.rag.index import retirer_document

                retirer_document(document_id)
            except Exception:
                pass
        raise
    session.refresh(document)
    return document


def reindexer_document(
    session: Session, utilisateur: Utilisateur, document_id: str
) -> Document:
    utilisateur = _charger_utilisateur(session, utilisateur)
    _exiger_admin(utilisateur)
    document = session.get(Document, document_id)
    if document is None:
        raise ErreurMetier("DONNEES_INVALIDES", "Ce document est introuvable.")
    if document.statut != StatutDocument.actif:
        raise ErreurMetier(
            "DONNEES_INVALIDES",
            "Seul un document actif peut être réindexé.",
        )
    _indexer(document)
    return document
