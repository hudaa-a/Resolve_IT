"""Quantités et lignes imposées de la section 8. Un second lancement ne duplique rien."""

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from core.base import SessionLocal
from core.modeles import (
    Equipement,
    EtatService,
    Incident,
    PersonneTouchee,
    Role,
    Service,
    Site,
    StatutIncident,
    StatutTicket,
    Systeme,
    Ticket,
    Utilisateur,
)
from scripts.init_db import initialiser


def _compte(session, modele) -> int:
    return session.scalar(select(func.count()).select_from(modele)) or 0


def _jour(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def setup_module() -> None:
    initialiser(reset=True)


def test_quantites_section_8():
    with SessionLocal() as session:
        assert _compte(session, Site) == 3
        noms_sites = set(session.scalars(select(Site.nom)))
        assert noms_sites == {"Casablanca", "Rabat", "Marrakech"}

        assert session.scalar(
            select(func.count()).select_from(Utilisateur).where(Utilisateur.role == Role.utilisateur)
        ) == 12
        assert session.scalar(
            select(func.count()).select_from(Utilisateur).where(Utilisateur.role == Role.technicien)
        ) == 3
        assert session.scalar(
            select(func.count()).select_from(Utilisateur).where(Utilisateur.role == Role.administrateur)
        ) == 1
        assert _compte(session, Equipement) == 30
        assert _compte(session, Service) == 8
        assert _compte(session, Ticket) == 25
        numeros = list(session.scalars(select(Ticket.numero).order_by(Ticket.numero)))
        assert numeros == [f"INC-{n}" for n in range(1021, 1046)]


def test_imane_portable_teletravail_vpn():
    with SessionLocal() as session:
        imane = session.get(Utilisateur, "imane")
        assert imane is not None
        assert imane.teletravail is True
        portable = session.scalar(
            select(Equipement).where(
                Equipement.utilisateur_id == "imane",
                Equipement.type == "portable",
                Equipement.systeme == Systeme.windows,
            )
        )
        assert portable is not None
        vpn = session.get(Service, "SRV-VPN")
        assert vpn is not None
        assert vpn.critique is True
        assert vpn.etat == EtatService.operationnel


def test_reda_inc_1042_wifi_cloture_hier():
    with SessionLocal() as session:
        ticket = session.get(Ticket, "INC-1042")
        assert ticket is not None
        assert ticket.demandeur_id == "reda"
        assert ticket.service_id == "SRV-WIFI"
        assert ticket.statut == StatutTicket.cloture
        assert ticket.cloture_le is not None
        hier = datetime.now(timezone.utc) - timedelta(days=1)
        assert abs((_jour(ticket.cloture_le) - hier).total_seconds()) < 3600


def test_reda_inc_1030_wifi_cloture_il_y_a_20_jours():
    with SessionLocal() as session:
        ticket = session.get(Ticket, "INC-1030")
        assert ticket is not None
        assert ticket.demandeur_id == "reda"
        assert ticket.service_id == "SRV-WIFI"
        assert ticket.statut == StatutTicket.cloture
        assert ticket.cloture_le is not None
        cible = datetime.now(timezone.utc) - timedelta(days=20)
        assert abs((_jour(ticket.cloture_le) - cible).total_seconds()) < 3600


def test_lina_portable_windows():
    with SessionLocal() as session:
        portable = session.scalar(
            select(Equipement).where(
                Equipement.utilisateur_id == "lina",
                Equipement.type == "portable",
                Equipement.systeme == Systeme.windows,
            )
        )
        assert portable is not None


def test_imane_inc_1038_en_cours():
    with SessionLocal() as session:
        ticket = session.get(Ticket, "INC-1038")
        assert ticket is not None
        assert ticket.demandeur_id == "imane"
        assert ticket.statut == StatutTicket.en_cours


def test_panne_messagerie_casablanca():
    with SessionLocal() as session:
        incident = session.scalar(
            select(Incident).where(
                Incident.service_id == "SRV-MSG",
                Incident.site_id == "CAS",
                Incident.statut == StatutIncident.en_cours,
            )
        )
        assert incident is not None


def test_panne_wifi_rabat_avec_utilisateur_rabat():
    with SessionLocal() as session:
        incident = session.scalar(
            select(Incident).where(
                Incident.service_id == "SRV-WIFI",
                Incident.site_id == "RAB",
                Incident.statut == StatutIncident.en_cours,
            )
        )
        assert incident is not None
        personnes = session.scalars(
            select(PersonneTouchee).where(PersonneTouchee.incident_id == incident.id)
        ).all()
        ids = [p.utilisateur_id for p in personnes]
        utilisateurs = session.scalars(select(Utilisateur).where(Utilisateur.id.in_(ids))).all()
        assert any(u.site_id == "RAB" for u in utilisateurs)


def test_imprimante_2e_etage_casablanca_sans_incident():
    with SessionLocal() as session:
        imprimante = session.scalar(
            select(Equipement).where(
                Equipement.type == "imprimante",
                Equipement.site_id == "CAS",
                Equipement.emplacement == "2e étage",
            )
        )
        assert imprimante is not None
        incident = session.scalar(
            select(Incident).where(
                Incident.service_id == "SRV-IMP",
                Incident.site_id == "CAS",
                Incident.statut == StatutIncident.en_cours,
            )
        )
        assert incident is None
        tickets = session.scalars(
            select(Ticket).where(Ticket.equipement_id == imprimante.id)
        ).all()
        assert tickets == []


def test_second_lancement_ne_duplique_rien():
    with SessionLocal() as session:
        avant = {
            "utilisateurs": _compte(session, Utilisateur),
            "equipements": _compte(session, Equipement),
            "tickets": _compte(session, Ticket),
            "sites": _compte(session, Site),
            "services": _compte(session, Service),
        }
    initialiser(reset=False)
    with SessionLocal() as session:
        assert _compte(session, Utilisateur) == avant["utilisateurs"]
        assert _compte(session, Equipement) == avant["equipements"]
        assert _compte(session, Ticket) == avant["tickets"]
        assert _compte(session, Site) == avant["sites"]
        assert _compte(session, Service) == avant["services"]


def test_mots_de_passe_haches():
    with SessionLocal() as session:
        imane = session.get(Utilisateur, "imane")
        assert imane is not None
        assert imane.mot_de_passe_hash != "ResolvIT-demo"
        assert imane.mot_de_passe_hash.startswith("$2")
