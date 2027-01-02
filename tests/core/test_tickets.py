"""Transitions, réouverture, doublon, équipement, droits et historique."""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from core.erreurs import ErreurMetier
from core.modeles import HistoriqueTicket, Priorite, StatutTicket, maintenant_utc
from core.services.priorite import heures_pour_priorite
from core.services.tickets import (
    changer_statut,
    cloturer_ticket,
    completer_ticket,
    consigner_intervention,
    creer_ticket,
    modifier_priorite,
    obtenir_ticket,
    reaffecter_ticket,
    rouvrir_ticket,
)
from tests.core.conftest import charger

TRANSITIONS_AUTORISEES = [
    (StatutTicket.ouvert, StatutTicket.en_cours),
    (StatutTicket.ouvert, StatutTicket.cloture),
    (StatutTicket.en_cours, StatutTicket.resolu),
    (StatutTicket.en_cours, StatutTicket.cloture),
    (StatutTicket.resolu, StatutTicket.cloture),
    (StatutTicket.resolu, StatutTicket.rouvert),
    (StatutTicket.cloture, StatutTicket.rouvert),
    (StatutTicket.rouvert, StatutTicket.en_cours),
    (StatutTicket.rouvert, StatutTicket.cloture),
]

TRANSITIONS_INTERDITES = [
    (StatutTicket.ouvert, StatutTicket.resolu),
    (StatutTicket.ouvert, StatutTicket.rouvert),
    (StatutTicket.en_cours, StatutTicket.ouvert),
    (StatutTicket.resolu, StatutTicket.en_cours),
    (StatutTicket.rouvert, StatutTicket.resolu),
]


def _creer(session, demandeur="imane"):
    utilisateur = charger(session, demandeur)
    resultat = creer_ticket(
        session,
        utilisateur,
        titre="VPN instable",
        description="Le tunnel se coupe.",
        categorie="vpn",
        impact=1,
        urgence=2,
        equipement_id="EQ-001" if demandeur == "imane" else None,
        service_id="SRV-VPN",
    )
    return resultat["numero"]


def _amener(session, numero: str, cible: StatutTicket) -> None:
    admin = charger(session, "admin")
    ticket = obtenir_ticket(session, admin, numero)
    if ticket.statut == cible:
        return
    chemin = {
        StatutTicket.en_cours: [StatutTicket.en_cours],
        StatutTicket.resolu: [StatutTicket.en_cours, StatutTicket.resolu],
        StatutTicket.cloture: [StatutTicket.cloture],
        StatutTicket.rouvert: [StatutTicket.cloture, StatutTicket.rouvert],
    }
    for statut in chemin[cible]:
        changer_statut(session, admin, numero, statut)


def test_creation_attribue_un_numero_sans_collision(session):
    premier = _creer(session)
    second = _creer(session)
    assert premier != second
    assert premier.startswith("INC-")
    assert int(second[4:]) == int(premier[4:]) + 1
    admin = charger(session, "admin")
    ticket = obtenir_ticket(session, admin, premier)
    assert ticket.statut == StatutTicket.ouvert
    assert ticket.historique
    assert ticket.historique[0].auteur_id == "imane"
    assert ticket.historique[0].action == "creation"


def test_impact_invalide_a_la_creation(session):
    imane = charger(session, "imane")
    with pytest.raises(ErreurMetier) as exc:
        creer_ticket(
            session,
            imane,
            titre="Test",
            description="Impact hors bornes.",
            categorie="vpn",
            impact=4,
            urgence=2,
            equipement_id="EQ-001",
            service_id="SRV-VPN",
        )
    assert exc.value.code == "IMPACT_INVALIDE"


def test_equipement_non_attribue(session):
    imane = charger(session, "imane")
    with pytest.raises(ErreurMetier) as exc:
        creer_ticket(
            session,
            imane,
            titre="Imprimante",
            description="Bourrage.",
            categorie="imprimante",
            impact=1,
            urgence=1,
            equipement_id="EQ-003",
            service_id="SRV-IMP",
        )
    assert exc.value.code == "EQUIPEMENT_NON_ATTRIBUE"


def test_doublon_incident_refuse_la_creation(session):
    karim = charger(session, "karim")
    with pytest.raises(ErreurMetier) as exc:
        creer_ticket(
            session,
            karim,
            titre="Wi-Fi coupé",
            description="Plus de réseau sans fil.",
            categorie="reseau",
            impact=2,
            urgence=2,
            equipement_id="EQ-009",
            service_id="SRV-WIFI",
        )
    assert exc.value.code == "DOUBLON_INCIDENT"
    assert exc.value.details.get("incident_id") == "PAN-002"


def test_ticket_autre_utilisateur_introuvable(session):
    lina = charger(session, "lina")
    with pytest.raises(ErreurMetier) as exc:
        obtenir_ticket(session, lina, "INC-1038")
    assert exc.value.code == "TICKET_INTROUVABLE"


def test_utilisateur_ne_peut_pas_cloturer_le_ticket_d_un_autre(session):
    lina = charger(session, "lina")
    with pytest.raises(ErreurMetier) as exc:
        cloturer_ticket(session, lina, "INC-1038")
    assert exc.value.code == "TICKET_INTROUVABLE"


@pytest.mark.parametrize("depart,arrivee", TRANSITIONS_AUTORISEES)
def test_transitions_autorisees(session, depart, arrivee):
    numero = _creer(session)
    _amener(session, numero, depart)
    admin = charger(session, "admin")
    ticket = changer_statut(session, admin, numero, arrivee, commentaire="Transition autorisée.")
    assert ticket.statut == arrivee
    derniere = sorted(ticket.historique, key=lambda h: h.id)[-1]
    assert derniere.auteur_id == "admin"
    assert derniere.nouveau_statut == arrivee.value
    assert derniere.ancien_statut == depart.value


@pytest.mark.parametrize("depart,arrivee", TRANSITIONS_INTERDITES)
def test_cinq_transitions_interdites(session, depart, arrivee):
    numero = _creer(session)
    _amener(session, numero, depart)
    admin = charger(session, "admin")
    with pytest.raises(ErreurMetier) as exc:
        changer_statut(session, admin, numero, arrivee)
    assert exc.value.code == "TRANSITION_INTERDITE"
    ticket = obtenir_ticket(session, admin, numero)
    assert ticket.statut == depart


def test_reouverture_apres_un_jour(session):
    reda = charger(session, "reda")
    ticket = rouvrir_ticket(session, reda, "INC-1042", commentaire="Le Wi-Fi coupe encore.")
    assert ticket.statut == StatutTicket.rouvert
    assert ticket.historique[-1].auteur_id == "reda"


def test_reouverture_apres_vingt_jours(session):
    reda = charger(session, "reda")
    with pytest.raises(ErreurMetier) as exc:
        rouvrir_ticket(session, reda, "INC-1030")
    assert exc.value.code == "DELAI_REOUVERTURE_DEPASSE"
    ticket = obtenir_ticket(session, reda, "INC-1030")
    assert ticket.statut == StatutTicket.cloture


def test_reouverture_recalcule_echeance(session):
    numero = _creer(session)
    imane = charger(session, "imane")
    cloturer_ticket(session, imane, numero, commentaire="Clos pour le test.")
    ticket = obtenir_ticket(session, imane, numero)
    ticket.echeance = datetime(2020, 1, 1, tzinfo=timezone.utc)
    session.commit()

    avant = maintenant_utc()
    ticket = rouvrir_ticket(session, imane, numero, commentaire="Le VPN coupe encore.")
    apres = maintenant_utc()

    assert ticket.statut == StatutTicket.rouvert
    assert ticket.priorite == Priorite.P3
    heures = heures_pour_priorite(ticket.priorite)
    assert heures == 24
    echeance = ticket.echeance
    if echeance.tzinfo is None:
        echeance = echeance.replace(tzinfo=timezone.utc)
    assert echeance.year != 2020
    assert avant + timedelta(hours=heures) - timedelta(seconds=5) <= echeance
    assert echeance <= apres + timedelta(hours=heures) + timedelta(seconds=5)


def test_utilisateur_complete_et_cloture_son_ticket(session):
    numero = _creer(session)
    imane = charger(session, "imane")
    ticket = completer_ticket(
        session,
        imane,
        numero,
        symptomes="Coupure toutes les dix minutes.",
        essais_realises="Redémarrage du client VPN.",
        commentaire="Toujours en panne.",
    )
    assert "Coupure" in ticket.description
    ticket = cloturer_ticket(session, imane, numero, commentaire="Résolu de mon côté.")
    assert ticket.statut == StatutTicket.cloture
    actions = [ligne.action for ligne in ticket.historique]
    assert "completion" in actions
    assert "cloture" in actions


def test_technicien_priorite_affectation_intervention(session):
    numero = _creer(session)
    amal = charger(session, "amal")
    ticket = reaffecter_ticket(session, amal, numero, "amal")
    assert ticket.technicien_id == "amal"
    ticket = changer_statut(session, amal, numero, StatutTicket.en_cours)
    ticket = consigner_intervention(session, amal, numero, "Contrôle du client VPN.")
    assert ticket.interventions
    ticket = modifier_priorite(session, amal, numero, priorite="P1")
    assert ticket.priorite.value == "P1"
    historique = session.scalars(
        select(HistoriqueTicket).where(HistoriqueTicket.ticket_numero == numero)
    ).all()
    assert {ligne.auteur_id for ligne in historique} <= {"imane", "amal"}
    assert all(ligne.cree_le is not None for ligne in historique)


def test_utilisateur_ne_change_pas_le_statut_en_cours(session):
    numero = _creer(session)
    imane = charger(session, "imane")
    with pytest.raises(ErreurMetier) as exc:
        changer_statut(session, imane, numero, StatutTicket.en_cours)
    assert exc.value.code == "ACCES_REFUSE"
