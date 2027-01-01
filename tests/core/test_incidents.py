"""Recherche, doublon, signalement, déclaration et résolution."""

import pytest

from core.erreurs import ErreurMetier
from core.modeles import StatutIncident
from core.services.incidents import (
    declarer_incident,
    rechercher_incidents,
    resoudre_incident,
    signaler_incident,
)
from tests.core.conftest import charger


def test_recherche_par_service_site_et_periode(session):
    imane = charger(session, "imane")
    incidents = rechercher_incidents(
        session, imane, service_id="SRV-MSG", site_id="CAS", periode_jours=2
    )
    assert any(incident.id == "PAN-001" for incident in incidents)
    hors_site = rechercher_incidents(session, imane, service_id="SRV-MSG", site_id="RAB")
    assert hors_site == []


def test_declaration_doublon(session):
    amal = charger(session, "amal")
    with pytest.raises(ErreurMetier) as exc:
        declarer_incident(session, amal, "Autre panne Wi-Fi", "SRV-WIFI", "RAB")
    assert exc.value.code == "DOUBLON_INCIDENT"


def test_signaler_ajoute_sans_creer_de_ticket(session):
    hind = charger(session, "hind")
    incident = signaler_incident(session, hind, "PAN-002")
    ids = {personne.utilisateur_id for personne in incident.personnes}
    assert "hind" in ids
    encore = signaler_incident(session, hind, "PAN-002")
    assert len(encore.personnes) == len(incident.personnes)


def test_declaration_puis_resolution(session):
    amal = charger(session, "amal")
    incident = declarer_incident(session, amal, "Imprimantes Casa", "SRV-IMP", "CAS")
    assert incident.statut == StatutIncident.en_cours
    assert incident.id.startswith("PAN-")
    resolu = resoudre_incident(session, amal, incident.id)
    assert resolu.statut == StatutIncident.resolu
    assert resolu.fin is not None


def test_utilisateur_ne_declare_pas(session):
    imane = charger(session, "imane")
    with pytest.raises(ErreurMetier) as exc:
        declarer_incident(session, imane, "Panne", "SRV-SAV", "CAS")
    assert exc.value.code == "ACCES_REFUSE"
