"""Découpe une procédure par étape, les autres documents par section."""

from __future__ import annotations

import re

from ai.rag.extraction import MOTIF_ETAPE

MOTIF_SECTION = re.compile(r"^##\s+(.+)$", re.MULTILINE)


def decouper(texte: str, type_document: str) -> list[dict]:
    if type_document == "procedure":
        return _decouper_procedure(texte)
    return _decouper_sections(texte)


def _decouper_procedure(texte: str) -> list[dict]:
    fragments = []
    etapes = list(MOTIF_ETAPE.finditer(texte))
    if not etapes:
        return _decouper_sections(texte)

    preambule = texte[: etapes[0].start()].strip()
    if preambule:
        fragments.append({"contenu": preambule, "numero_etape": None, "etape": None})

    for index, match in enumerate(etapes):
        debut = match.start()
        fin = etapes[index + 1].start() if index + 1 < len(etapes) else len(texte)
        bloc = texte[debut:fin].strip()
        # La section finale reste hors de la dernière étape.
        coupe = re.search(r"\n##\s+Si le problème persiste", bloc)
        suite = ""
        if coupe:
            suite = bloc[coupe.start() :].strip()
            bloc = bloc[: coupe.start()].strip()
        numero = int(match.group(1))
        fragments.append(
            {
                "contenu": bloc,
                "numero_etape": numero,
                "etape": f"Étape {numero}",
            }
        )
        if suite:
            fragments.append({"contenu": suite, "numero_etape": None, "etape": None})
    return fragments


def _decouper_sections(texte: str) -> list[dict]:
    titres = list(MOTIF_SECTION.finditer(texte))
    if not titres:
        contenu = texte.strip()
        return [{"contenu": contenu, "numero_etape": None, "etape": None}] if contenu else []

    fragments = []
    preambule = texte[: titres[0].start()].strip()
    if preambule:
        fragments.append({"contenu": preambule, "numero_etape": None, "etape": None})
    for index, match in enumerate(titres):
        debut = match.start()
        fin = titres[index + 1].start() if index + 1 < len(titres) else len(texte)
        bloc = texte[debut:fin].strip()
        if bloc:
            fragments.append({"contenu": bloc, "numero_etape": None, "etape": None})
    return fragments
