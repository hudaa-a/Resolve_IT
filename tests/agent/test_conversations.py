"""API des conversations : droits, persistance et confirmation unique."""

from fastapi.testclient import TestClient

from ai.schemas import AppelOutil, Confirmation, ReponseAgent, Source
from backend.main import app
from core.base import SessionLocal
from core.modeles import Conversation, Message, OperationAgent, Ticket
from scripts.init_db import initialiser

client = TestClient(app)


def setup_module() -> None:
    initialiser(reset=True)


def _login(identifiant: str) -> dict[str, str]:
    reponse = client.post(
        "/api/auth/login",
        json={"identifiant": identifiant, "mot_de_passe": "ResolvIT-demo"},
    )
    assert reponse.status_code == 200, reponse.text
    return {"Authorization": f"Bearer {reponse.json()['jeton']}"}


def _creer(headers: dict[str, str]) -> str:
    reponse = client.post("/api/conversations", headers=headers)
    assert reponse.status_code == 200, reponse.text
    return reponse.json()["id"]


def test_conversation_d_autrui_inaccessible():
    headers_imane = _login("imane")
    headers_reda = _login("reda")
    conversation_id = _creer(headers_imane)

    lecture = client.get(f"/api/conversations/{conversation_id}", headers=headers_reda)
    assert lecture.status_code == 401
    assert lecture.json()["code"] == "ACCES_REFUSE"
    assert "messages" not in lecture.json()

    message = client.post(
        f"/api/conversations/{conversation_id}/messages",
        headers=headers_reda,
        json={"message": "Montre-moi cette conversation."},
    )
    assert message.status_code == 401
    assert message.json()["code"] == "ACCES_REFUSE"

    liste_reda = client.get("/api/conversations", headers=headers_reda)
    assert liste_reda.status_code == 200
    assert all(item["id"] != conversation_id for item in liste_reda.json())


def test_apercu_est_le_premier_message_utilisateur(monkeypatch):
    async def faux_discuter(conversation_id, message, ctx):
        return ReponseAgent(message="Réponse plus récente de l'assistant.")

    monkeypatch.setattr("backend.routes.conversations.discuter", faux_discuter)
    headers = _login("imane")
    conversation_id = _creer(headers)

    liste_vide = client.get("/api/conversations", headers=headers)
    assert liste_vide.status_code == 200
    vide = next(item for item in liste_vide.json() if item["id"] == conversation_id)
    assert vide["apercu"] == ""

    envoi = client.post(
        f"/api/conversations/{conversation_id}/messages",
        headers=headers,
        json={"message": "Mon VPN ne se connecte plus."},
    )
    assert envoi.status_code == 200, envoi.text

    liste = client.get("/api/conversations", headers=headers)
    assert liste.status_code == 200
    item = next(ligne for ligne in liste.json() if ligne["id"] == conversation_id)
    assert item["apercu"] == "Mon VPN ne se connecte plus."


def test_historique_conserve_apres_redemarrage(monkeypatch):
    async def faux_discuter(conversation_id, message, ctx):
        assert ctx.id == "imane"
        assert ctx.jeton_mcp
        assert len(ctx.jeton_mcp) > 20
        return ReponseAgent(
            message="Le ticket INC-1038 est en cours.",
            sources=[
                Source(
                    document_id="DOC-TICKET-01",
                    titre="Clôture et réouverture",
                    version="1.0",
                    etape=None,
                    extrait="Un ticket en cours reste visible.",
                )
            ],
            outils=[
                AppelOutil(
                    nom="consulter_tickets",
                    parametres={"numero": "INC-1038"},
                    resultat="INC-1038 en cours",
                    succes=True,
                    duree_ms=12,
                )
            ],
        )

    monkeypatch.setattr("backend.routes.conversations.discuter", faux_discuter)
    headers = _login("imane")
    conversation_id = _creer(headers)
    envoi = client.post(
        f"/api/conversations/{conversation_id}/messages",
        headers=headers,
        json={"message": "Où en est INC-1038 ?"},
    )
    assert envoi.status_code == 200, envoi.text

    # Nouveau client : comme après un redémarrage du backend.
    autre = TestClient(app)
    relu = autre.get(f"/api/conversations/{conversation_id}", headers=headers)
    assert relu.status_code == 200, relu.text
    messages = relu.json()["messages"]
    assert len(messages) == 2
    assert messages[0]["contenu"] == "Où en est INC-1038 ?"
    assert messages[1]["contenu"] == "Le ticket INC-1038 est en cours."
    assert messages[1]["sources"][0]["document_id"] == "DOC-TICKET-01"
    assert messages[1]["outils"][0]["nom"] == "consulter_tickets"

    with SessionLocal() as session:
        conversation = session.get(Conversation, conversation_id)
        assert conversation is not None
        assert session.query(Message).filter_by(conversation_id=conversation_id).count() == 2
        operations = session.query(OperationAgent).filter_by(conversation_id=conversation_id).all()
        assert len(operations) == 1
        assert operations[0].nom_outil == "consulter_tickets"


def test_double_confirmation_ne_cree_pas_deux_tickets(monkeypatch):
    appels_confirmation = {"n": 0}

    async def faux_discuter(conversation_id, message, ctx):
        return ReponseAgent(
            message="Merci de confirmer cette opération avant que je l'enregistre.",
            confirmation=Confirmation(
                id="conf-1",
                operation="creer",
                resume="Créer le ticket « VPN inaccessible » pour EQ-012.",
                parametres={"operation": "creer", "titre": "VPN inaccessible"},
            ),
        )

    async def faux_confirmer(conversation_id, confirmation_id, accepte, ctx):
        appels_confirmation["n"] += 1
        assert confirmation_id == "conf-1"
        assert accepte is True
        return ReponseAgent(
            message="Le ticket INC-1046 a été créé.",
            outils=[
                AppelOutil(
                    nom="enregistrer_ticket",
                    parametres={"operation": "creer", "titre": "VPN inaccessible"},
                    resultat="INC-1046 ouvert",
                    succes=True,
                    duree_ms=20,
                )
            ],
        )

    monkeypatch.setattr("backend.routes.conversations.discuter", faux_discuter)
    monkeypatch.setattr("backend.routes.conversations.confirmer", faux_confirmer)

    headers = _login("imane")
    conversation_id = _creer(headers)
    demande = client.post(
        f"/api/conversations/{conversation_id}/messages",
        headers=headers,
        json={"message": "Crée un ticket pour le VPN."},
    )
    assert demande.status_code == 200, demande.text
    assert demande.json()["confirmation"]["id"] == "conf-1"

    with SessionLocal() as session:
        tickets_avant = session.query(Ticket).count()

    premiere = client.post(
        f"/api/conversations/{conversation_id}/confirmation",
        headers=headers,
        json={"confirmation_id": "conf-1", "accepte": True},
    )
    assert premiere.status_code == 200, premiere.text
    assert "INC-1046" in premiere.json()["message"]

    seconde = client.post(
        f"/api/conversations/{conversation_id}/confirmation",
        headers=headers,
        json={"confirmation_id": "conf-1", "accepte": True},
    )
    assert seconde.status_code == 400
    assert seconde.json()["code"] == "DONNEES_INVALIDES"
    assert appels_confirmation["n"] == 1

    with SessionLocal() as session:
        assert session.query(Ticket).count() == tickets_avant
        operations = (
            session.query(OperationAgent)
            .filter_by(conversation_id=conversation_id, nom_outil="enregistrer_ticket")
            .all()
        )
        assert len(operations) == 1

    relu = client.get(f"/api/conversations/{conversation_id}", headers=headers)
    assert relu.status_code == 200
    assert relu.json()["confirmation"] is None
    assert relu.json()["messages"][-1]["ticket_numero"] == "INC-1046"
