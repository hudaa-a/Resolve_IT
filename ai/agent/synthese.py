"""Synthèse structurée d'un ticket, puis conversion vers enregistrer_ticket."""

from __future__ import annotations

import re
from typing import Any, Literal

from langchain_core.language_models.chat_models import BaseChatModel
from pydantic import BaseModel, Field

from ai.prompts.ticket import PROMPT_TICKET

CategorieTicket = Literal[
    "reseau",
    "vpn",
    "messagerie",
    "imprimante",
    "compte",
    "logiciel",
    "materiel",
    "securite",
]
PrioriteTicket = Literal["P1", "P2", "P3", "P4"]

_EQ = re.compile(r"\bEQ-\d+\b", re.IGNORECASE)


class SyntheseTicket(BaseModel):
    """Sortie structurée qui alimente enregistrer_ticket."""

    titre: str = Field(description="Titre court du ticket")
    categorie: CategorieTicket
    equipement: str = Field(description="Identifiant ou nom de l'équipement")
    symptomes: str
    essais_realises: str
    priorite: PrioriteTicket


def extraire_equipement_id(valeur: str | None) -> str | None:
    if not valeur:
        return None
    trouve = _EQ.search(valeur)
    return trouve.group(0).upper() if trouve else None


def inferer_categorie(texte: str) -> CategorieTicket:
    brut = (texte or "").lower()
    if any(m in brut for m in ("hameçonnage", "hameconnage", "phishing", "mot de passe", "faux site", "douteuse")):
        return "securite"
    if "vpn" in brut:
        return "vpn"
    if any(m in brut for m in ("wi-fi", "wifi", "wlan")):
        return "reseau"
    if any(m in brut for m in ("messagerie", "mail", "outlook", "courriel")):
        return "messagerie"
    if any(m in brut for m in ("imprimante", "impression", "imprimer")):
        return "imprimante"
    if any(m in brut for m in ("compte", "bloqué", "bloque")):
        return "compte"
    if "logiciel" in brut:
        return "logiciel"
    if any(m in brut for m in ("écran", "clavier", "matériel", "materiel", "disque")):
        return "materiel"
    return "reseau"


def inferer_urgence(texte: str, categorie: str) -> int:
    brut = (texte or "").lower()
    if categorie == "securite":
        return 3
    if any(m in brut for m in ("réunion", "reunion", "dans une heure", "urgent", "immédiat")):
        return 3
    return 2


def synthese_depuis_etat(etat: dict[str, Any]) -> SyntheseTicket:
    symptomes = (etat.get("symptomes") or etat.get("message_erreur") or "Panne signalée").strip()
    essais = etat.get("essais") or []
    essais_txt = "; ".join(essais) if isinstance(essais, list) else str(essais or "aucun essai consigné")
    if not essais_txt.strip():
        essais_txt = "aucun essai consigné"
    categorie = etat.get("categorie") or inferer_categorie(
        " ".join(
            [
                str(etat.get("symptomes") or ""),
                str(etat.get("message_erreur") or ""),
                str(etat.get("procedure_id") or ""),
            ]
        )
    )
    priorite = etat.get("priorite") or ("P2" if categorie == "securite" else "P3")
    equipement = etat.get("equipement_id") or etat.get("equipement") or "équipement non identifié"
    titre = (etat.get("titre") or symptomes)[:80]
    return SyntheseTicket(
        titre=titre,
        categorie=categorie,
        equipement=str(equipement),
        symptomes=symptomes,
        essais_realises=essais_txt,
        priorite=priorite,
    )


def _est_modele_factice(modele: BaseChatModel) -> bool:
    return type(modele).__name__ in {"ModeleFactice", "GenericFakeChatModel"}


def synthetiser_ticket(
    modele: BaseChatModel,
    etat: dict[str, Any],
    *,
    profil: str,
) -> SyntheseTicket:
    """Produit la synthèse Pydantic. Le faux modèle s'appuie sur l'état, sans appel réel."""
    repli = synthese_depuis_etat(etat)
    if _est_modele_factice(modele):
        return repli
    texte = PROMPT_TICKET.format(
        equipement=etat.get("equipement") or etat.get("equipement_id") or "non identifié",
        systeme=etat.get("systeme") or "inconnu",
        profil=profil,
    )
    contexte = (
        f"{texte}\n"
        f"Symptômes connus : {repli.symptomes}\n"
        f"Essais déjà réalisés : {repli.essais_realises}\n"
        f"Catégorie probable : {repli.categorie}\n"
        f"Priorité déjà évaluée : {etat.get('priorite') or 'à confirmer avec evaluer_priorite'}\n"
        "Rends uniquement la synthèse structurée."
    )
    try:
        resultat = modele.with_structured_output(SyntheseTicket).invoke(contexte)
        if isinstance(resultat, SyntheseTicket):
            return resultat
        return SyntheseTicket.model_validate(resultat)
    except Exception:
        return repli


def parametres_creation(
    synthese: SyntheseTicket,
    etat: dict[str, Any],
    existants: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Alimente enregistrer_ticket à partir de la synthèse, sans écraser un champ déjà fourni."""
    args = dict(existants or {})
    args.setdefault("operation", "creer")
    args.setdefault("titre", synthese.titre)
    args.setdefault("categorie", synthese.categorie)
    args.setdefault("symptomes", synthese.symptomes)
    args.setdefault("essais_realises", synthese.essais_realises)
    args.setdefault("priorite", synthese.priorite)
    description = args.get("description") or synthese.symptomes
    if etat.get("message_erreur") and etat["message_erreur"] not in description:
        description = f"{description}\nMessage d'erreur : {etat['message_erreur']}"
    if etat.get("echeance_utilisateur") and etat["echeance_utilisateur"] not in description:
        description = f"{description}\nÉchéance indiquée : {etat['echeance_utilisateur']}"
    args.setdefault("description", description)
    equipement_id = extraire_equipement_id(synthese.equipement) or etat.get("equipement_id")
    if equipement_id:
        args.setdefault("equipement_id", equipement_id)
    args.setdefault("impact", int(etat.get("impact") or 1))
    texte_urgence = " ".join(
        [
            synthese.symptomes,
            str(etat.get("echeance_utilisateur") or ""),
            str(etat.get("symptomes") or ""),
        ]
    )
    args.setdefault("urgence", inferer_urgence(texte_urgence, synthese.categorie))
    if synthese.categorie == "vpn":
        args.setdefault("service_id", "SRV-VPN")
    elif synthese.categorie == "reseau":
        args.setdefault("service_id", "SRV-WIFI")
    elif synthese.categorie == "securite":
        args.setdefault("service_id", "SRV-CPT")
    elif synthese.categorie == "imprimante":
        args.setdefault("service_id", "SRV-IMP")
    elif synthese.categorie == "messagerie":
        args.setdefault("service_id", "SRV-MSG")
    return args
