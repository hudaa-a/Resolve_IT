"""Incidents globaux : recherche, doublon, signalement, déclaration et résolution."""

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from core.erreurs import ErreurMetier
from core.modeles import (
    Incident,
    PersonneTouchee,
    Role,
    Service,
    Site,
    StatutIncident,
    Utilisateur,
    maintenant_utc,
)


def _charger_utilisateur(session: Session, utilisateur: Utilisateur) -> Utilisateur:
    if utilisateur is None:
        raise ErreurMetier("ACCES_REFUSE")
    charge = session.get(Utilisateur, utilisateur.id)
    if charge is None:
        raise ErreurMetier("ACCES_REFUSE")
    return charge


def _options():
    return (
        joinedload(Incident.service),
        joinedload(Incident.site),
        selectinload(Incident.personnes),
    )


def incident_en_cours(session: Session, service_id: str, site_id: str) -> Incident | None:
    return session.scalar(
        select(Incident).where(
            Incident.service_id == service_id,
            Incident.site_id == site_id,
            Incident.statut == StatutIncident.en_cours,
        )
    )


def rechercher_incidents(
    session: Session,
    utilisateur: Utilisateur,
    service_id: str | None = None,
    site_id: str | None = None,
    periode_jours: int | None = None,
    statut: str | None = None,
    texte: str | None = None,
) -> list[Incident]:
    _charger_utilisateur(session, utilisateur)
    requete = select(Incident).options(*_options()).order_by(Incident.debut.desc())
    if service_id:
        requete = requete.where(Incident.service_id == service_id)
    if site_id:
        requete = requete.where(Incident.site_id == site_id)
    if statut:
        try:
            requete = requete.where(Incident.statut == StatutIncident(statut))
        except ValueError as exc:
            raise ErreurMetier("DONNEES_INVALIDES", "Le statut d'incident n'est pas valide.") from exc
    if periode_jours is not None:
        if periode_jours < 0:
            raise ErreurMetier("DONNEES_INVALIDES", "La période indiquée n'est pas valide.")
        depuis = maintenant_utc() - timedelta(days=periode_jours)
        requete = requete.where(Incident.debut >= depuis)
    if texte:
        motif = f"%{texte.strip()}%"
        requete = requete.where(Incident.titre.ilike(motif))
    return list(session.scalars(requete).unique())


def obtenir_incident(session: Session, utilisateur: Utilisateur, incident_id: str) -> Incident:
    _charger_utilisateur(session, utilisateur)
    incident = session.scalar(
        select(Incident).options(*_options()).where(Incident.id == incident_id)
    )
    if incident is None:
        raise ErreurMetier("DONNEES_INVALIDES", "Cet incident est introuvable.")
    return incident


def _prochain_id(session: Session) -> str:
    ids = session.scalars(select(Incident.id)).all()
    maximum = 0
    for identifiant in ids:
        if identifiant.startswith("PAN-"):
            try:
                maximum = max(maximum, int(identifiant[4:]))
            except ValueError:
                continue
    return f"PAN-{maximum + 1:03d}"


def declarer_incident(
    session: Session,
    utilisateur: Utilisateur,
    titre: str,
    service_id: str,
    site_id: str,
) -> Incident:
    utilisateur = _charger_utilisateur(session, utilisateur)
    if utilisateur.role not in (Role.technicien, Role.administrateur):
        raise ErreurMetier("ACCES_REFUSE")
    if not titre or not titre.strip():
        raise ErreurMetier("DONNEES_INVALIDES", "Le titre est obligatoire.")
    if session.get(Service, service_id) is None:
        raise ErreurMetier("DONNEES_INVALIDES", "Le service indiqué est introuvable.")
    if session.get(Site, site_id) is None:
        raise ErreurMetier("DONNEES_INVALIDES", "Le site indiqué est introuvable.")

    doublon = incident_en_cours(session, service_id, site_id)
    if doublon is not None:
        raise ErreurMetier(
            "DOUBLON_INCIDENT",
            details={"incident_id": doublon.id, "service_id": service_id, "site_id": site_id},
        )

    dernier_erreur: Exception | None = None
    for _ in range(8):
        incident = Incident(
            id=_prochain_id(session),
            titre=titre.strip(),
            service_id=service_id,
            site_id=site_id,
            statut=StatutIncident.en_cours,
            debut=maintenant_utc(),
        )
        session.add(incident)
        try:
            session.commit()
            return obtenir_incident(session, utilisateur, incident.id)
        except IntegrityError as exc:
            dernier_erreur = exc
            session.rollback()
            utilisateur = _charger_utilisateur(session, utilisateur)
    raise ErreurMetier(
        "DONNEES_INVALIDES",
        "Impossible d'attribuer un numéro d'incident.",
        details={"cause": str(dernier_erreur) if dernier_erreur else ""},
    )


def resoudre_incident(
    session: Session, utilisateur: Utilisateur, incident_id: str
) -> Incident:
    utilisateur = _charger_utilisateur(session, utilisateur)
    if utilisateur.role not in (Role.technicien, Role.administrateur):
        raise ErreurMetier("ACCES_REFUSE")
    incident = obtenir_incident(session, utilisateur, incident_id)
    if incident.statut == StatutIncident.resolu:
        raise ErreurMetier("DONNEES_INVALIDES", "Cet incident est déjà résolu.")
    incident.statut = StatutIncident.resolu
    incident.fin = maintenant_utc()
    session.commit()
    return obtenir_incident(session, utilisateur, incident_id)


def signaler_incident(
    session: Session, utilisateur: Utilisateur, incident_id: str
) -> Incident:
    utilisateur = _charger_utilisateur(session, utilisateur)
    incident = obtenir_incident(session, utilisateur, incident_id)
    if incident.statut != StatutIncident.en_cours:
        raise ErreurMetier("DONNEES_INVALIDES", "Cet incident n'est plus en cours.")

    deja = session.scalar(
        select(PersonneTouchee).where(
            PersonneTouchee.incident_id == incident.id,
            PersonneTouchee.utilisateur_id == utilisateur.id,
        )
    )
    if deja is None:
        session.add(
            PersonneTouchee(
                incident_id=incident.id,
                utilisateur_id=utilisateur.id,
                signale_le=maintenant_utc(),
            )
        )
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
    return obtenir_incident(session, utilisateur, incident_id)
