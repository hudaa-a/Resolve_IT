from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.main import app
from core.base import SessionLocal
from core.modeles import Role, Utilisateur
from scripts.init_db import initialiser

client = TestClient(app)


def setup_module() -> None:
    initialiser(reset=True)


def test_login_et_moi_trois_roles():
    for identifiant, role in (
        ("imane", "utilisateur"),
        ("amal", "technicien"),
        ("admin", "administrateur"),
    ):
        login = client.post(
            "/api/auth/login",
            json={"identifiant": identifiant, "mot_de_passe": "ResolvIT-demo"},
        )
        assert login.status_code == 200, login.text
        jeton = login.json()["jeton"]
        moi = client.get("/api/auth/moi", headers={"Authorization": f"Bearer {jeton}"})
        assert moi.status_code == 200
        assert moi.json()["role"] == role
        assert moi.json()["identifiant"] == identifiant


def test_login_refuse_mauvais_mot_de_passe():
    reponse = client.post(
        "/api/auth/login",
        json={"identifiant": "imane", "mot_de_passe": "faux"},
    )
    assert reponse.status_code == 401
    corps = reponse.json()
    assert corps["code"] == "ACCES_REFUSE"
    assert "message" in corps
    assert "details" in corps


def test_validation_login_format_contrat():
    reponse = client.post("/api/auth/login", json={"identifiant": "imane"})
    assert reponse.status_code == 400
    corps = reponse.json()
    assert corps["code"] == "DONNEES_INVALIDES"
    assert corps["message"]
    assert "details" in corps


def test_moi_sans_jeton():
    reponse = client.get("/api/auth/moi")
    assert reponse.status_code == 401
    assert reponse.json()["code"] == "ACCES_REFUSE"


def test_role_recharge_en_base():
    login = client.post(
        "/api/auth/login",
        json={"identifiant": "lina", "mot_de_passe": "ResolvIT-demo"},
    )
    jeton = login.json()["jeton"]
    with SessionLocal() as session:
        lina = session.scalar(select(Utilisateur).where(Utilisateur.id == "lina"))
        assert lina is not None
        lina.role = Role.technicien
        session.commit()
    try:
        moi = client.get("/api/auth/moi", headers={"Authorization": f"Bearer {jeton}"})
        assert moi.status_code == 200
        assert moi.json()["role"] == "technicien"
    finally:
        with SessionLocal() as session:
            lina = session.scalar(select(Utilisateur).where(Utilisateur.id == "lina"))
            assert lina is not None
            lina.role = Role.utilisateur
            session.commit()
