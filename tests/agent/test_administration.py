"""Administration : rôles, comptes, journal et statistiques."""

from fastapi.testclient import TestClient
from backend.main import app
from core.base import SessionLocal
from core.modeles import Conversation, OperationAgent
from scripts.init_db import initialiser

client = TestClient(app)


def setup_module() -> None:
    initialiser(reset=True)


def _jeton(identifiant: str, mot_de_passe: str = "ResolvIT-demo") -> str:
    login = client.post(
        "/api/auth/login",
        json={"identifiant": identifiant, "mot_de_passe": mot_de_passe},
    )
    assert login.status_code == 200, login.text
    return login.json()["jeton"]


def _entetes(identifiant: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {_jeton(identifiant)}"}


def test_statistiques_technicien_et_administrateur():
    for identifiant in ("amal", "admin"):
        reponse = client.get("/api/statistiques/tickets", headers=_entetes(identifiant))
        assert reponse.status_code == 200, reponse.text
        corps = reponse.json()
        assert corps["total"] == 25
        assert corps["par_categorie"]["vpn"] >= 1
        assert corps["par_priorite"]["P2"] >= 1
        assert corps["par_statut"]["ouvert"] >= 1
        assert set(corps["par_categorie"]) >= {"reseau", "vpn", "imprimante"}
        assert set(corps["par_priorite"]) == {"P1", "P2", "P3", "P4"}
        assert set(corps["par_statut"]) >= {"ouvert", "en_cours", "cloture"}


def test_statistiques_refusees_a_l_utilisateur():
    reponse = client.get("/api/statistiques/tickets", headers=_entetes("imane"))
    assert reponse.status_code == 401
    assert reponse.json()["code"] == "ACCES_REFUSE"


def test_statistiques_sans_jeton():
    reponse = client.get("/api/statistiques/tickets")
    assert reponse.status_code == 401
    assert reponse.json()["code"] == "ACCES_REFUSE"


def test_comptes_reserves_a_l_administrateur():
    liste_admin = client.get("/api/utilisateurs", headers=_entetes("admin"))
    assert liste_admin.status_code == 200, liste_admin.text
    identifiants = {compte["identifiant"] for compte in liste_admin.json()}
    assert "imane" in identifiants
    assert "admin" in identifiants
    assert all("mot_de_passe" not in compte and "mot_de_passe_hash" not in compte for compte in liste_admin.json())

    for identifiant in ("imane", "amal"):
        refuse = client.get("/api/utilisateurs", headers=_entetes(identifiant))
        assert refuse.status_code == 401
        assert refuse.json()["code"] == "ACCES_REFUSE"

        creation = client.post(
            "/api/utilisateurs",
            headers=_entetes(identifiant),
            json={
                "identifiant": "nouveau",
                "nom": "Nouveau",
                "mot_de_passe": "ResolvIT-demo",
                "role": "utilisateur",
                "site_id": "CAS",
            },
        )
        assert creation.status_code == 401
        assert creation.json()["code"] == "ACCES_REFUSE"

        patch = client.patch(
            "/api/utilisateurs/lina",
            headers=_entetes(identifiant),
            json={"role": "technicien"},
        )
        assert patch.status_code == 401
        assert patch.json()["code"] == "ACCES_REFUSE"


def test_creation_role_et_desactivation():
    creation = client.post(
        "/api/utilisateurs",
        headers=_entetes("admin"),
        json={
            "identifiant": "nora",
            "nom": "Nora",
            "mot_de_passe": "ResolvIT-demo",
            "role": "utilisateur",
            "site_id": "RAB",
            "teletravail": True,
        },
    )
    assert creation.status_code == 200, creation.text
    assert creation.json()["identifiant"] == "nora"
    assert creation.json()["role"] == "utilisateur"
    assert creation.json()["actif"] is True

    connexion = client.post(
        "/api/auth/login",
        json={"identifiant": "nora", "mot_de_passe": "ResolvIT-demo"},
    )
    assert connexion.status_code == 200

    role = client.patch(
        "/api/utilisateurs/nora",
        headers=_entetes("admin"),
        json={"role": "technicien"},
    )
    assert role.status_code == 200, role.text
    assert role.json()["role"] == "technicien"

    stats = client.get("/api/statistiques/tickets", headers=_entetes("nora"))
    assert stats.status_code == 200

    desactive = client.patch(
        "/api/utilisateurs/nora",
        headers=_entetes("admin"),
        json={"actif": False},
    )
    assert desactive.status_code == 200, desactive.text
    assert desactive.json()["actif"] is False

    refuse = client.post(
        "/api/auth/login",
        json={"identifiant": "nora", "mot_de_passe": "ResolvIT-demo"},
    )
    assert refuse.status_code == 401
    assert refuse.json()["code"] == "ACCES_REFUSE"

    jeton_avant = connexion.json()["jeton"]
    moi = client.get("/api/auth/moi", headers={"Authorization": f"Bearer {jeton_avant}"})
    assert moi.status_code == 401


def test_journal_reserve_a_l_administrateur():
    with SessionLocal() as session:
        conversation = Conversation(id="journal-admin-1", utilisateur_id="imane")
        session.add(conversation)
        session.flush()
        session.add(
            OperationAgent(
                conversation_id=conversation.id,
                utilisateur_id="imane",
                nom_outil="consulter_tickets",
                parametres_json='{"numero": "INC-1038"}',
                resultat="INC-1038 en cours",
                succes=True,
                duree_ms=12,
            )
        )
        session.commit()

    journal = client.get("/api/journal-agent", headers=_entetes("admin"))
    assert journal.status_code == 200, journal.text
    lignes = journal.json()
    assert any(ligne["nom_outil"] == "consulter_tickets" for ligne in lignes)
    assert all("jeton" not in str(ligne).lower() for ligne in lignes)

    for identifiant in ("imane", "amal"):
        refuse = client.get("/api/journal-agent", headers=_entetes(identifiant))
        assert refuse.status_code == 401
        assert refuse.json()["code"] == "ACCES_REFUSE"
