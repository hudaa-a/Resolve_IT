from fastapi.testclient import TestClient

from backend.main import app

client = TestClient(app)


def test_sante():
    reponse = client.get("/api/sante")
    assert reponse.status_code == 200
    assert reponse.json() == {"statut": "ok"}
