"""Extraction et nettoyage des documents PDF, DOCX, TXT et MD."""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from pypdf import PdfReader

MOTIF_ETAPE = re.compile(r"Étape\s+(\d+)\s*:", re.IGNORECASE)


def extraire(chemin: Path) -> str:
    suffixe = chemin.suffix.lower()
    if suffixe == ".pdf":
        texte = _extraire_pdf(chemin)
    elif suffixe == ".docx":
        texte = _extraire_docx(chemin)
    elif suffixe in {".txt", ".md"}:
        texte = chemin.read_text(encoding="utf-8")
    else:
        raise ValueError(f"Format non pris en charge : {chemin.suffix}")
    return nettoyer(texte)


def _extraire_pdf(chemin: Path) -> str:
    lecteur = PdfReader(str(chemin))
    pages = [page.extract_text() or "" for page in lecteur.pages]
    return "\n".join(pages)


def _extraire_docx(chemin: Path) -> str:
    document = Document(str(chemin))
    lignes = []
    for paragraphe in document.paragraphs:
        texte = paragraphe.text.strip()
        if not texte:
            continue
        style = paragraphe.style.name if paragraphe.style is not None else ""
        if style.startswith("Heading 2"):
            lignes.append(f"## {texte}")
        elif style.startswith("Heading"):
            lignes.append(f"# {texte}")
        else:
            lignes.append(texte)
    return "\n".join(lignes)


def nettoyer(texte: str) -> str:
    texte = texte.replace("\r\n", "\n").replace("\r", "\n").replace("\u00a0", " ")
    if texte.startswith("---"):
        parties = texte.split("---", 2)
        if len(parties) == 3:
            texte = parties[2]
    lignes = []
    for ligne in texte.split("\n"):
        ligne = re.sub(r"[ \t]+", " ", ligne).strip()
        lignes.append(ligne)
    texte = "\n".join(lignes)
    texte = re.sub(r"\n{3,}", "\n\n", texte)
    return texte.strip()
