"""Routes tickets : chaque chemin, bon rôle, mauvais rôle, sans jeton."""

from fastapi.testclient import TestClient

from backend.main import app
from scripts.init_db import initialiser

client = TestClient(app)


def setup_module() -> None:
    initialiser(reset=True)


def _jeton(identifiant: str) -> str:
    login = client.post(
        "/api/auth/login",
        json={"identifiant": identifiant, "mot_de_passe": "ResolvIT-demo"},
    )
    assert login.status_code == 200, login.text
    return login.json()["jeton"]


def _entetes(identifiant: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {_jeton(identifiant)}"}


def _corps_creation(**extra) -> dict:
    corps = {
        "titre": "VPN instable",
        "description": "Le tunnel se coupe.",
        "categorie": "vpn",
        "impact": 1,
        "urgence": 2,
        "equipement_id": "EQ-001",
        "service_id": "SRV-VPN",
    }
    corps.update(extra)
    return corps


def _creer(identifiant: str = "imane", **extra) -> str:
    reponse = client.post("/api/tickets", headers=_entetes(identifiant), json=_corps_creation(**extra))
    assert reponse.status_code == 200, reponse.text
    return reponse.json()["numero"]


def _sans_jeton(methode: str, chemin: str, **kwargs):
    return getattr(client, methode)(chemin, **kwargs)


def test_get_tickets_roles_et_sans_jeton():
    for identifiant in ("imane", "amal", "admin"):
        reponse = client.get("/api/tickets", headers=_entetes(identifiant))
        assert reponse.status_code == 200, reponse.text
        assert isinstance(reponse.json(), list)
        assert reponse.json()
        assert "numero" in reponse.json()[0]

    numeros_imane = {item["numero"] for item in client.get("/api/tickets", headers=_entetes("imane")).json()}
    assert "INC-1038" in numeros_imane
    assert "INC-1045" not in numeros_imane

    refuse = _sans_jeton("get", "/api/tickets")
    assert refuse.status_code == 401
    assert refuse.json()["code"] == "ACCES_REFUSE"


def test_get_tickets_filtres_et_tri():
    reponse = client.get(
        "/api/tickets",
        headers=_entetes("admin"),
        params={"statut": "en_cours", "priorite": "P2", "categorie": "vpn"},
    )
    assert reponse.status_code == 200
    assert all(
        item["statut"] == "en_cours" and item["priorite"] == "P2" and item["categorie"] == "vpn"
        for item in reponse.json()
    )

    file = client.get(
        "/api/tickets",
        headers=_entetes("amal"),
        params={"tri": "priorite_echeance"},
    )
    assert file.status_code == 200
    priorites = [item["priorite"] for item in file.json()]
    assert priorites == sorted(priorites)


def test_post_tickets_roles_et_sans_jeton():
    for identifiant, extra in (
        ("imane", {}),
        ("amal", {"equipement_id": "EQ-020"}),
        ("admin", {"equipement_id": "EQ-023"}),
    ):
        reponse = client.post("/api/tickets", headers=_entetes(identifiant), json=_corps_creation(**extra))
        assert reponse.status_code == 200, reponse.text
        assert reponse.json()["numero"].startswith("INC-")
        assert reponse.json()["statut"] == "ouvert"

    sans = _sans_jeton("post", "/api/tickets", json=_corps_creation())
    assert sans.status_code == 401
    assert sans.json()["code"] == "ACCES_REFUSE"


def test_post_tickets_doublon_incident():
    reponse = client.post(
        "/api/tickets",
        headers=_entetes("karim"),
        json=_corps_creation(
            titre="Wi-Fi coupé",
            description="Plus de réseau sans fil.",
            categorie="reseau",
            equipement_id="EQ-009",
            service_id="SRV-WIFI",
        ),
    )
    assert reponse.status_code == 400
    corps = reponse.json()
    assert corps["code"] == "DOUBLON_INCIDENT"
    assert corps["details"]["incident_id"] == "PAN-002"


def test_get_ticket_roles_mauvais_et_sans_jeton():
    for identifiant in ("imane", "amal", "admin"):
        reponse = client.get("/api/tickets/INC-1038", headers=_entetes(identifiant))
        assert reponse.status_code == 200, reponse.text
        fiche = reponse.json()
        assert fiche["numero"] == "INC-1038"
        assert "historique" in fiche
        assert "commentaires" in fiche
        assert "interventions" in fiche
        assert "transitions_autorisees" in fiche

    autre = client.get("/api/tickets/INC-1038", headers=_entetes("lina"))
    assert autre.status_code == 404
    assert autre.json()["code"] == "TICKET_INTROUVABLE"

    autre_tech = client.get("/api/tickets/INC-1028", headers=_entetes("amal"))
    assert autre_tech.status_code == 404
    assert autre_tech.json()["code"] == "TICKET_INTROUVABLE"

    sans = _sans_jeton("get", "/api/tickets/INC-1038")
    assert sans.status_code == 401
    assert sans.json()["code"] == "ACCES_REFUSE"


def test_post_statut_roles_mauvais_et_sans_jeton():
    numero = _creer()
    pris = client.post(
        f"/api/tickets/{numero}/statut",
        headers=_entetes("amal"),
        json={"statut": "en_cours", "commentaire": "Prise en charge."},
    )
    assert pris.status_code == 200, pris.text
    assert pris.json()["statut"] == "en_cours"

    numero_user = _creer()
    cloture = client.post(
        f"/api/tickets/{numero_user}/statut",
        headers=_entetes("imane"),
        json={"statut": "cloture", "commentaire": "Résolu de mon côté."},
    )
    assert cloture.status_code == 200, cloture.text
    assert cloture.json()["statut"] == "cloture"

    admin = client.post(
        f"/api/tickets/{numero}/statut",
        headers=_entetes("admin"),
        json={"statut": "resolu"},
    )
    assert admin.status_code == 200, admin.text

    interdit = client.post(
        f"/api/tickets/{_creer()}/statut",
        headers=_entetes("imane"),
        json={"statut": "en_cours"},
    )
    assert interdit.status_code == 401
    assert interdit.json()["code"] == "ACCES_REFUSE"

    sans = _sans_jeton("post", "/api/tickets/INC-1038/statut", json={"statut": "cloture"})
    assert sans.status_code == 401
    assert sans.json()["code"] == "ACCES_REFUSE"


def test_post_commentaires_roles_et_sans_jeton():
    numero = _creer()
    for identifiant in ("imane", "amal", "admin"):
        reponse = client.post(
            f"/api/tickets/{numero}/commentaires",
            headers=_entetes(identifiant),
            json={"texte": f"Commentaire de {identifiant}."},
        )
        assert reponse.status_code == 200, reponse.text
        assert reponse.json()["commentaires"]

    autre = client.post(
        "/api/tickets/INC-1038/commentaires",
        headers=_entetes("lina"),
        json={"texte": "Je ne devrais pas voir ce ticket."},
    )
    assert autre.status_code == 404
    assert autre.json()["code"] == "TICKET_INTROUVABLE"

    sans = _sans_jeton("post", "/api/tickets/INC-1038/commentaires", json={"texte": "Sans jeton."})
    assert sans.status_code == 401
    assert sans.json()["code"] == "ACCES_REFUSE"


def test_post_interventions_roles_mauvais_et_sans_jeton():
    numero = _creer()
    client.patch(
        f"/api/tickets/{numero}/affectation",
        headers=_entetes("amal"),
        json={"technicien_id": "amal"},
    )
    for identifiant in ("amal", "admin"):
        reponse = client.post(
            f"/api/tickets/{numero}/interventions",
            headers=_entetes(identifiant),
            json={"compte_rendu": f"Intervention de {identifiant}."},
        )
        assert reponse.status_code == 200, reponse.text
        assert reponse.json()["interventions"]

    mauvais = client.post(
        f"/api/tickets/{numero}/interventions",
        headers=_entetes("imane"),
        json={"compte_rendu": "Tentative utilisateur."},
    )
    assert mauvais.status_code == 401
    assert mauvais.json()["code"] == "ACCES_REFUSE"

    sans = _sans_jeton(
        "post",
        f"/api/tickets/{numero}/interventions",
        json={"compte_rendu": "Sans jeton."},
    )
    assert sans.status_code == 401
    assert sans.json()["code"] == "ACCES_REFUSE"


def test_patch_affectation_roles_mauvais_et_sans_jeton():
    numero = _creer()
    for identifiant, cible in (("amal", "amal"), ("admin", "yanis")):
        reponse = client.patch(
            f"/api/tickets/{numero}/affectation",
            headers=_entetes(identifiant),
            json={"technicien_id": cible},
        )
        assert reponse.status_code == 200, reponse.text
        assert reponse.json()["technicien"]["id"] == cible
        # Remettre dans la file pour le tour suivant.
        client.patch(
            f"/api/tickets/{numero}/affectation",
            headers=_entetes("admin"),
            json={"technicien_id": None},
        )

    mauvais = client.patch(
        f"/api/tickets/{numero}/affectation",
        headers=_entetes("imane"),
        json={"technicien_id": "amal"},
    )
    assert mauvais.status_code == 401
    assert mauvais.json()["code"] == "ACCES_REFUSE"

    sans = _sans_jeton("patch", f"/api/tickets/{numero}/affectation", json={"technicien_id": "amal"})
    assert sans.status_code == 401
    assert sans.json()["code"] == "ACCES_REFUSE"


def test_patch_priorite_roles_mauvais_et_sans_jeton():
    numero = _creer()
    client.patch(
        f"/api/tickets/{numero}/affectation",
        headers=_entetes("amal"),
        json={"technicien_id": "amal"},
    )
    for identifiant, priorite in (("amal", "P1"), ("admin", "P3")):
        reponse = client.patch(
            f"/api/tickets/{numero}/priorite",
            headers=_entetes(identifiant),
            json={"priorite": priorite},
        )
        assert reponse.status_code == 200, reponse.text
        assert reponse.json()["priorite"] == priorite

    mauvais = client.patch(
        f"/api/tickets/{numero}/priorite",
        headers=_entetes("imane"),
        json={"priorite": "P1"},
    )
    assert mauvais.status_code == 401
    assert mauvais.json()["code"] == "ACCES_REFUSE"

    sans = _sans_jeton("patch", f"/api/tickets/{numero}/priorite", json={"priorite": "P1"})
    assert sans.status_code == 401
    assert sans.json()["code"] == "ACCES_REFUSE"


def test_evaluer_priorite_roles_et_sans_jeton():
    for identifiant in ("imane", "amal", "admin"):
        reponse = client.post(
            "/api/tickets/evaluer-priorite",
            headers=_entetes(identifiant),
            json={"impact": 1, "urgence": 3, "service_id": "SRV-VPN", "categorie": "vpn"},
        )
        assert reponse.status_code == 200, reponse.text
        corps = reponse.json()
        assert corps["priorite"] in {"P1", "P2", "P3", "P4"}
        assert corps["explication"]
        assert corps["echeance"]

    sans = _sans_jeton(
        "post",
        "/api/tickets/evaluer-priorite",
        json={"impact": 1, "urgence": 2},
    )
    assert sans.status_code == 401
    assert sans.json()["code"] == "ACCES_REFUSE"


def test_transitions_utilisateur_limitees_sur_la_fiche():
    fiche = client.get("/api/tickets/INC-1038", headers=_entetes("imane")).json()
    assert fiche["transitions_autorisees"] == ["cloture"]
    fiche_tech = client.get("/api/tickets/INC-1038", headers=_entetes("amal")).json()
    assert "resolu" in fiche_tech["transitions_autorisees"]
    assert "cloture" in fiche_tech["transitions_autorisees"]
