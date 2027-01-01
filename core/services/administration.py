"""Comptes, journal de l'agent et statistiques des tickets."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone

import bcrypt
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from core.erreurs import ErreurMetier
from core.modeles import (
    Categorie,
    OperationAgent,
    Priorite,
    Role,
    Site,
    StatutTicket,
    Ticket,
    Utilisateur,
)

_IDENTIFIANT = re.compile(r"^[a-z][a-z0-9._-]{1,31}$")
_MOT_DE_PASSE_MIN = 8


def _iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc).isoformat()


def _charger_utilisateur(session: Session, utilisateur: Utilisateur) -> Utilisateur:
    if utilisateur is None:
        raise ErreurMetier("ACCES_REFUSE")
    charge = session.get(Utilisateur, utilisateur.id)
    if charge is None:
        raise ErreurMetier("ACCES_REFUSE")
    return charge


def _exiger_admin(utilisateur: Utilisateur) -> None:
    if utilisateur.role != Role.administrateur:
        raise ErreurMetier("ACCES_REFUSE")


def _exiger_stats(utilisateur: Utilisateur) -> None:
    if utilisateur.role not in (Role.technicien, Role.administrateur):
        raise ErreurMetier("ACCES_REFUSE")


def _hash(mot_de_passe: str) -> str:
    return bcrypt.hashpw(mot_de_passe.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _compte_public(utilisateur: Utilisateur) -> dict:
    return {
        "id": utilisateur.id,
        "identifiant": utilisateur.identifiant,
        "nom": utilisateur.nom,
        "role": utilisateur.role.value,
        "site_id": utilisateur.site_id,
        "site": utilisateur.site.nom if utilisateur.site else None,
        "teletravail": utilisateur.teletravail,
        "actif": utilisateur.actif is not False,
        "cree_le": _iso(utilisateur.cree_le),
    }


def lister_comptes(session: Session, utilisateur: Utilisateur) -> list[dict]:
    utilisateur = _charger_utilisateur(session, utilisateur)
    _exiger_admin(utilisateur)
    comptes = session.scalars(
        select(Utilisateur)
        .options(joinedload(Utilisateur.site))
        .order_by(Utilisateur.identifiant)
    ).all()
    return [_compte_public(compte) for compte in comptes]


def creer_compte(
    session: Session,
    utilisateur: Utilisateur,
    *,
    identifiant: str,
    nom: str,
    mot_de_passe: str,
    role: str,
    site_id: str,
    teletravail: bool = False,
) -> dict:
    utilisateur = _charger_utilisateur(session, utilisateur)
    _exiger_admin(utilisateur)

    identifiant = (identifiant or "").strip().lower()
    nom = (nom or "").strip()
    if not _IDENTIFIANT.match(identifiant):
        raise ErreurMetier(
            "DONNEES_INVALIDES",
            "L'identifiant doit commencer par une lettre et contenir 2 à 32 caractères.",
        )
    if not nom:
        raise ErreurMetier("DONNEES_INVALIDES", "Le nom est obligatoire.")
    if not mot_de_passe or len(mot_de_passe) < _MOT_DE_PASSE_MIN:
        raise ErreurMetier(
            "DONNEES_INVALIDES",
            "Le mot de passe doit contenir au moins 8 caractères.",
        )
    try:
        role_enum = Role(role)
    except ValueError as exc:
        raise ErreurMetier("DONNEES_INVALIDES", "Le rôle indiqué n'est pas valide.") from exc
    site = session.get(Site, site_id)
    if site is None:
        raise ErreurMetier("DONNEES_INVALIDES", "Le site indiqué est inconnu.")

    compte = Utilisateur(
        id=identifiant,
        identifiant=identifiant,
        nom=nom,
        mot_de_passe_hash=_hash(mot_de_passe),
        role=role_enum,
        site_id=site.id,
        teletravail=bool(teletravail),
        actif=True,
    )
    session.add(compte)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise ErreurMetier("DONNEES_INVALIDES", "Cet identifiant est déjà utilisé.") from exc
    session.refresh(compte)
    compte = session.get(Utilisateur, compte.id, options=[joinedload(Utilisateur.site)])
    return _compte_public(compte)


def modifier_compte(
    session: Session,
    utilisateur: Utilisateur,
    compte_id: str,
    *,
    role: str | None = None,
    actif: bool | None = None,
) -> dict:
    utilisateur = _charger_utilisateur(session, utilisateur)
    _exiger_admin(utilisateur)
    if role is None and actif is None:
        raise ErreurMetier("DONNEES_INVALIDES", "Indiquez un rôle ou un état de compte.")

    compte = session.get(Utilisateur, compte_id, options=[joinedload(Utilisateur.site)])
    if compte is None:
        raise ErreurMetier("DONNEES_INVALIDES", "Ce compte est introuvable.")

    if role is not None:
        try:
            compte.role = Role(role)
        except ValueError as exc:
            raise ErreurMetier("DONNEES_INVALIDES", "Le rôle indiqué n'est pas valide.") from exc
    if actif is not None:
        if compte.id == utilisateur.id and actif is False:
            raise ErreurMetier(
                "DONNEES_INVALIDES",
                "Vous ne pouvez pas désactiver votre propre compte.",
            )
        compte.actif = bool(actif)

    session.commit()
    session.refresh(compte)
    compte = session.get(Utilisateur, compte.id, options=[joinedload(Utilisateur.site)])
    return _compte_public(compte)


def lister_journal(session: Session, utilisateur: Utilisateur) -> list[dict]:
    utilisateur = _charger_utilisateur(session, utilisateur)
    _exiger_admin(utilisateur)
    lignes = session.scalars(
        select(OperationAgent)
        .options(joinedload(OperationAgent.utilisateur))
        .order_by(OperationAgent.cree_le.desc(), OperationAgent.id.desc())
    ).all()
    resultat = []
    for ligne in lignes:
        try:
            parametres = json.loads(ligne.parametres_json)
        except json.JSONDecodeError:
            parametres = {}
        resultat.append(
            {
                "id": ligne.id,
                "conversation_id": ligne.conversation_id,
                "utilisateur_id": ligne.utilisateur_id,
                "utilisateur": ligne.utilisateur.nom if ligne.utilisateur else None,
                "nom_outil": ligne.nom_outil,
                "parametres": parametres,
                "resultat": ligne.resultat,
                "succes": ligne.succes,
                "duree_ms": ligne.duree_ms,
                "confirmation_id": ligne.confirmation_id,
                "cree_le": _iso(ligne.cree_le),
            }
        )
    return resultat


def _compter(session: Session, colonne, valeurs) -> dict[str, int]:
    comptes = {valeur.value: 0 for valeur in valeurs}
    lignes = session.execute(select(colonne, func.count()).group_by(colonne)).all()
    for valeur, nombre in lignes:
        cle = valeur.value if hasattr(valeur, "value") else str(valeur)
        comptes[cle] = int(nombre)
    return comptes


def statistiques_tickets(session: Session, utilisateur: Utilisateur) -> dict:
    utilisateur = _charger_utilisateur(session, utilisateur)
    _exiger_stats(utilisateur)
    total = session.scalar(select(func.count()).select_from(Ticket)) or 0
    return {
        "total": int(total),
        "par_categorie": _compter(session, Ticket.categorie, Categorie),
        "par_priorite": _compter(session, Ticket.priorite, Priorite),
        "par_statut": _compter(session, Ticket.statut, StatutTicket),
    }
