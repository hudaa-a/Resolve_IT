"""Produit PDF, DOCX, TXT et manifest.json à partir de data/corpus/sources/."""

from __future__ import annotations

import json
from pathlib import Path

import yaml
from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

RACINE = Path(__file__).resolve().parent.parent
DOSSIER_SOURCES = RACINE / "data" / "corpus" / "sources"
DOSSIER_CORPUS = RACINE / "data" / "corpus"
FICHIER_MANIFESTE = DOSSIER_CORPUS / "manifest.json"

CHAMPS_OBLIGATOIRES = (
    "document_id",
    "titre",
    "type",
    "categorie",
    "systeme",
    "version",
    "statut",
    "format",
)
FORMATS = {"pdf", "docx", "txt"}
POLICE_PDF = "ResolvITSans"


def _trouver_police() -> Path:
    candidats = [
        Path("C:/Windows/Fonts/arial.ttf"),
        Path("/Library/Fonts/Arial.ttf"),
        Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"),
    ]
    for chemin in candidats:
        if chemin.exists():
            return chemin
    raise FileNotFoundError(
        "Aucune police TrueType utilisable pour générer les PDF du corpus."
    )


def _enregistrer_police() -> None:
    if POLICE_PDF not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont(POLICE_PDF, str(_trouver_police())))


def lire_source(chemin: Path) -> tuple[dict, str]:
    texte = chemin.read_text(encoding="utf-8")
    if not texte.startswith("---"):
        raise ValueError(f"{chemin.name} : en-tête YAML manquant.")
    parties = texte.split("---", 2)
    if len(parties) < 3:
        raise ValueError(f"{chemin.name} : en-tête YAML incomplet.")
    meta = yaml.safe_load(parties[1]) or {}
    manquants = [champ for champ in CHAMPS_OBLIGATOIRES if champ not in meta]
    if manquants:
        raise ValueError(f"{chemin.name} : champs manquants {', '.join(manquants)}.")
    meta["version"] = str(meta["version"])
    if meta["format"] not in FORMATS:
        raise ValueError(f"{chemin.name} : format inconnu {meta['format']}.")
    if meta["document_id"] != chemin.stem:
        raise ValueError(f"{chemin.name} : document_id différent du nom de fichier.")
    return meta, parties[2].strip() + "\n"


def _lignes(corps: str) -> list[str]:
    return [ligne.rstrip() for ligne in corps.splitlines()]


def ecrire_txt(chemin: Path, corps: str) -> None:
    chemin.write_text(corps, encoding="utf-8")


def ecrire_docx(chemin: Path, meta: dict, corps: str) -> None:
    document = Document()
    document.add_heading(meta["titre"], level=1)
    for ligne in _lignes(corps):
        if not ligne:
            continue
        if ligne.startswith("# "):
            continue
        if ligne.startswith("## "):
            document.add_heading(ligne[3:], level=2)
        else:
            document.add_paragraph(ligne)
    document.save(chemin)


def ecrire_pdf(chemin: Path, meta: dict, corps: str) -> None:
    _enregistrer_police()
    page = canvas.Canvas(str(chemin), pagesize=A4)
    largeur, hauteur = A4
    marge = 50
    y = hauteur - marge
    page.setTitle(meta["titre"])

    def nouvelle_page() -> None:
        nonlocal y
        page.showPage()
        y = hauteur - marge

    def ecrire(texte: str, taille: int, interligne: int) -> None:
        nonlocal y
        page.setFont(POLICE_PDF, taille)
        max_largeur = largeur - 2 * marge
        mots = texte.split()
        ligne = ""
        for mot in mots:
            essai = mot if not ligne else f"{ligne} {mot}"
            if page.stringWidth(essai, POLICE_PDF, taille) <= max_largeur:
                ligne = essai
            else:
                if y < marge:
                    nouvelle_page()
                    page.setFont(POLICE_PDF, taille)
                page.drawString(marge, y, ligne)
                y -= interligne
                ligne = mot
        if ligne:
            if y < marge:
                nouvelle_page()
                page.setFont(POLICE_PDF, taille)
            page.drawString(marge, y, ligne)
            y -= interligne

    ecrire(meta["titre"], 14, 20)
    y -= 8
    for ligne in _lignes(corps):
        if not ligne:
            y -= 8
            continue
        if ligne.startswith("# "):
            continue
        if ligne.startswith("## "):
            y -= 6
            ecrire(ligne, 12, 18)
        else:
            ecrire(ligne, 10, 14)
    page.save()


def generer() -> list[dict]:
    DOSSIER_CORPUS.mkdir(parents=True, exist_ok=True)
    sources = sorted(DOSSIER_SOURCES.glob("DOC-*.md"))
    if not sources:
        raise FileNotFoundError(f"Aucun document dans {DOSSIER_SOURCES}.")

    manifeste = []
    for source in sources:
        meta, corps = lire_source(source)
        nom_fichier = f"{meta['document_id']}.{meta['format']}"
        cible = DOSSIER_CORPUS / nom_fichier
        if meta["format"] == "txt":
            ecrire_txt(cible, corps)
        elif meta["format"] == "docx":
            ecrire_docx(cible, meta, corps)
        else:
            ecrire_pdf(cible, meta, corps)
        manifeste.append(
            {
                "document_id": meta["document_id"],
                "titre": meta["titre"],
                "type": meta["type"],
                "categorie": meta["categorie"],
                "systeme": meta["systeme"],
                "version": meta["version"],
                "statut": meta["statut"],
                "format": meta["format"],
                "chemin": f"data/corpus/{nom_fichier}",
                "source": f"data/corpus/sources/{source.name}",
            }
        )

    FICHIER_MANIFESTE.write_text(
        json.dumps({"documents": manifeste}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return manifeste


def main() -> None:
    documents = generer()
    print(f"Corpus généré : {len(documents)} documents.")
    for document in documents:
        print(
            f"  {document['document_id']:12} {document['statut']:9} "
            f"{document['format']:4} {document['titre']}"
        )


if __name__ == "__main__":
    main()
