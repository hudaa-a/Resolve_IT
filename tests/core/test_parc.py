"""Lecture du parc selon le rôle, écriture réservée à l'administrateur."""

import pytest

from core.erreurs import ErreurMetier
from core.modeles import EtatService
from core.services.parc import (
    lister_equipements,
    lister_services,
    modifier_equipement,
    modifier_service,
    obtenir_equipement,
)
from tests.core.conftest import charger


def test_utilisateur_voit_ses_equipements(session):
    imane = charger(session, "imane")
    fiches = lister_equipements(session, imane)
    assert fiches
    assert all(fiche.utilisateur_id == "imane" for fiche in fiches)
    portable = obtenir_equipement(session, imane, "EQ-001")
    assert portable.logiciels


def test_equipement_non_attribue_en_lecture(session):
    imane = charger(session, "imane")
    with pytest.raises(ErreurMetier) as exc:
        obtenir_equipement(session, imane, "EQ-003")
    assert exc.value.code == "EQUIPEMENT_NON_ATTRIBUE"


def test_administrateur_modifie_equipement_et_service(session):
    admin = charger(session, "admin")
    fiche = modifier_equipement(session, admin, "EQ-027", etat=EtatService.degrade)
    assert fiche.etat == EtatService.degrade
    service = modifier_service(session, admin, "SRV-SAV", etat=EtatService.degrade)
    assert service.etat == EtatService.degrade
    # Remet l'état pour ne pas gêner les autres modules.
    modifier_equipement(session, admin, "EQ-027", etat=EtatService.operationnel)
    modifier_service(session, admin, "SRV-SAV", etat=EtatService.operationnel)


def test_utilisateur_ne_modifie_pas_le_parc(session):
    imane = charger(session, "imane")
    with pytest.raises(ErreurMetier) as exc:
        modifier_service(session, imane, "SRV-VPN", etat=EtatService.degrade)
    assert exc.value.code == "ACCES_REFUSE"


def test_services_lisibles_par_tous(session):
    imane = charger(session, "imane")
    services = lister_services(session, imane)
    assert len(services) == 8
