"""Toute la matrice de la section 3, plus le plancher sécurité et l'impact invalide."""

import pytest

from core.erreurs import ErreurMetier
from core.services.priorite import evaluer_priorite
from tests.core.conftest import charger

# impact, urgence, service critique, priorité, heures
MATRICE = [
    (1, 1, False, "P4", 72),
    (1, 2, False, "P4", 72),
    (2, 1, False, "P4", 72),
    (1, 3, False, "P3", 24),
    (2, 2, False, "P3", 24),
    (3, 1, False, "P3", 24),
    (2, 3, False, "P2", 8),
    (3, 2, False, "P2", 8),
    (3, 3, False, "P1", 4),
    (1, 1, True, "P4", 72),
    (1, 2, True, "P3", 24),
    (2, 1, True, "P3", 24),
    (1, 3, True, "P2", 8),
    (2, 2, True, "P2", 8),
    (3, 1, True, "P2", 8),
    (2, 3, True, "P1", 4),
    (3, 2, True, "P1", 4),
    (3, 3, True, "P1", 4),
]


@pytest.mark.parametrize("impact,urgence,critique,priorite,heures", MATRICE)
def test_matrice_complete(session, impact, urgence, critique, priorite, heures):
    imane = charger(session, "imane")
    service_id = "SRV-VPN" if critique else "SRV-WIFI"
    resultat = evaluer_priorite(session, imane, impact, urgence, service_id=service_id)
    assert resultat["priorite"] == priorite
    assert resultat["echeance_heures"] == heures
    assert resultat["explication"]
    assert priorite in resultat["explication"]
    assert str(heures) in resultat["explication"]


def test_securite_minimum_p2(session):
    imane = charger(session, "imane")
    resultat = evaluer_priorite(
        session, imane, 1, 1, service_id="SRV-WIFI", categorie="securite"
    )
    assert resultat["priorite"] == "P2"
    assert resultat["echeance_heures"] == 8
    assert "sécurité" in resultat["explication"]


def test_securite_conserve_p1(session):
    imane = charger(session, "imane")
    resultat = evaluer_priorite(
        session, imane, 3, 3, service_id="SRV-VPN", categorie="securite"
    )
    assert resultat["priorite"] == "P1"
    assert resultat["echeance_heures"] == 4


@pytest.mark.parametrize("impact", [0, 4, -1, 9])
def test_impact_invalide(session, impact):
    imane = charger(session, "imane")
    with pytest.raises(ErreurMetier) as exc:
        evaluer_priorite(session, imane, impact, 2)
    assert exc.value.code == "IMPACT_INVALIDE"
