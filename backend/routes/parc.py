"""Routes parc, équipements, services, incidents et tableau de bord."""

from datetime import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.auth import utilisateur_courant
from core.base import get_session
from core.erreurs import ErreurMetier
from core.modeles import Equipement, Incident, Service, Ticket, Utilisateur
from core.services.incidents import (
    declarer_incident,
    rechercher_incidents,
    resoudre_incident,
    signaler_incident,
)
from core.services.parc import (
    creer_equipement,
    lister_equipements,
    lister_services,
    modifier_equipement,
    modifier_service,
    obtenir_equipement,
)
from core.services.tickets import lister_tickets

router = APIRouter()

_STATUTS_OUVERTS = {"ouvert", "en_cours", "rouvert"}


class CreationEquipement(BaseModel):
    nom: str
    type: str
    systeme: str
    site_id: str
    utilisateur_id: str | None = None
    emplacement: str | None = None
    etat: str = "operationnel"


class ModificationEquipement(BaseModel):
    nom: str | None = None
    type: str | None = None
    systeme: str | None = None
    site_id: str | None = None
    utilisateur_id: str | None = None
    emplacement: str | None = None
    etat: str | None = None
    detacher_utilisateur: bool = False


class ModificationService(BaseModel):
    nom: str | None = None
    critique: bool | None = None
    etat: str | None = None


class CreationIncident(BaseModel):
    titre: str
    service_id: str
    site_id: str


class ModificationIncident(BaseModel):
    statut: str | None = None


def _iso(valeur: datetime | None) -> str | None:
    if valeur is None:
        return None
    return valeur.isoformat()


def _equipement_public(equipement: Equipement, avec_logiciels: bool = False) -> dict:
    fiche = {
        "id": equipement.id,
        "nom": equipement.nom,
        "type": equipement.type,
        "systeme": equipement.systeme.value,
        "site_id": equipement.site_id,
        "site": equipement.site.nom if equipement.site else None,
        "utilisateur_id": equipement.utilisateur_id,
        "utilisateur": equipement.utilisateur.nom if equipement.utilisateur else None,
        "emplacement": equipement.emplacement,
        "etat": equipement.etat.value,
    }
    if avec_logiciels:
        fiche["logiciels"] = [
            {"id": logiciel.id, "nom": logiciel.nom, "version": logiciel.version}
            for logiciel in equipement.logiciels
        ]
    return fiche


def _service_public(service: Service) -> dict:
    return {
        "id": service.id,
        "nom": service.nom,
        "critique": service.critique,
        "etat": service.etat.value,
    }


def _incident_public(incident: Incident, utilisateur: Utilisateur) -> dict:
    personnes = incident.personnes or []
    return {
        "id": incident.id,
        "titre": incident.titre,
        "service_id": incident.service_id,
        "service": incident.service.nom if incident.service else None,
        "site_id": incident.site_id,
        "site": incident.site.nom if incident.site else None,
        "statut": incident.statut.value,
        "debut": _iso(incident.debut),
        "fin": _iso(incident.fin),
        "personnes_touchees": len(personnes),
        "deja_signale": any(p.utilisateur_id == utilisateur.id for p in personnes),
    }


def _ticket_public(ticket: Ticket) -> dict:
    return {
        "numero": ticket.numero,
        "titre": ticket.titre,
        "priorite": ticket.priorite.value,
        "statut": ticket.statut.value,
        "categorie": ticket.categorie.value,
        "echeance": _iso(ticket.echeance),
    }


@router.get("/tableau-de-bord")
def get_tableau_de_bord(
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    tickets = [
        ticket
        for ticket in lister_tickets(session, utilisateur)
        if ticket.statut.value in _STATUTS_OUVERTS
    ]
    incidents = rechercher_incidents(
        session,
        utilisateur,
        site_id=utilisateur.site_id,
        statut="en_cours",
    )
    return {
        "equipements": [
            _equipement_public(equipement)
            for equipement in lister_equipements(session, utilisateur)
        ],
        "services": [_service_public(service) for service in lister_services(session, utilisateur)],
        "tickets_ouverts": [_ticket_public(ticket) for ticket in tickets],
        "incidents": [_incident_public(incident, utilisateur) for incident in incidents],
    }


@router.get("/equipements")
def get_equipements(
    site: str | None = None,
    etat: str | None = None,
    texte: str | None = None,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> list[dict]:
    return [
        _equipement_public(equipement)
        for equipement in lister_equipements(
            session, utilisateur, site_id=site, etat=etat, texte=texte
        )
    ]


@router.get("/equipements/{equipement_id}")
def get_equipement(
    equipement_id: str,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    return _equipement_public(
        obtenir_equipement(session, utilisateur, equipement_id),
        avec_logiciels=True,
    )


@router.post("/equipements")
def post_equipement(
    creation: CreationEquipement,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    equipement = creer_equipement(
        session,
        utilisateur,
        nom=creation.nom,
        type=creation.type,
        systeme=creation.systeme,
        site_id=creation.site_id,
        utilisateur_id=creation.utilisateur_id,
        emplacement=creation.emplacement,
        etat=creation.etat,
    )
    return _equipement_public(equipement, avec_logiciels=True)


@router.patch("/equipements/{equipement_id}")
def patch_equipement(
    equipement_id: str,
    modification: ModificationEquipement,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    equipement = modifier_equipement(
        session,
        utilisateur,
        equipement_id,
        nom=modification.nom,
        type=modification.type,
        systeme=modification.systeme,
        site_id=modification.site_id,
        utilisateur_id=modification.utilisateur_id,
        emplacement=modification.emplacement,
        etat=modification.etat,
        detacher_utilisateur=modification.detacher_utilisateur,
    )
    return _equipement_public(equipement, avec_logiciels=True)


@router.get("/services")
def get_services(
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> list[dict]:
    return [_service_public(service) for service in lister_services(session, utilisateur)]


@router.patch("/services/{service_id}")
def patch_service(
    service_id: str,
    modification: ModificationService,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    service = modifier_service(
        session,
        utilisateur,
        service_id,
        nom=modification.nom,
        critique=modification.critique,
        etat=modification.etat,
    )
    return _service_public(service)


@router.get("/incidents")
def get_incidents(
    service: str | None = None,
    site: str | None = None,
    depuis: int | None = None,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> list[dict]:
    return [
        _incident_public(incident, utilisateur)
        for incident in rechercher_incidents(
            session,
            utilisateur,
            service_id=service,
            site_id=site,
            periode_jours=depuis,
        )
    ]


@router.post("/incidents")
def post_incident(
    creation: CreationIncident,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    incident = declarer_incident(
        session,
        utilisateur,
        titre=creation.titre,
        service_id=creation.service_id,
        site_id=creation.site_id,
    )
    return _incident_public(incident, utilisateur)


@router.patch("/incidents/{incident_id}")
def patch_incident(
    incident_id: str,
    modification: ModificationIncident,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    if modification.statut not in (None, "resolu"):
        raise ErreurMetier("DONNEES_INVALIDES", "Seul le passage à résolu est possible.")
    incident = resoudre_incident(session, utilisateur, incident_id)
    return _incident_public(incident, utilisateur)


@router.post("/incidents/{incident_id}/signaler")
def post_signaler(
    incident_id: str,
    utilisateur: Utilisateur = Depends(utilisateur_courant),
    session: Session = Depends(get_session),
) -> dict:
    incident = signaler_incident(session, utilisateur, incident_id)
    return _incident_public(incident, utilisateur)
