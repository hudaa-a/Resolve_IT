"""Routes parc, services, incidents et tableau de bord : droits et réponses."""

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


def test_tableau_de_bord_trois_roles():
    for identifiant in ("imane", "amal", "admin"):
        reponse = client.get("/api/tableau-de-bord", headers=_entetes(identifiant))
        assert reponse.status_code == 200, reponse.text
        corps = reponse.json()
        assert "equipements" in corps
        assert "services" in corps
        assert "tickets_ouverts" in corps
        assert "incidents" in corps
        assert len(corps["services"]) == 8


def test_tableau_de_bord_sans_jeton():
    reponse = client.get("/api/tableau-de-bord")
    assert reponse.status_code == 401
    assert reponse.json()["code"] == "ACCES_REFUSE"


def test_tableau_de_bord_utilisateur_voit_son_site_et_ses_tickets():
    reponse = client.get("/api/tableau-de-bord", headers=_entetes("imane"))
    assert reponse.status_code == 200, reponse.text
    corps = reponse.json()
    assert all(eq["utilisateur_id"] == "imane" for eq in corps["equipements"])
    numeros = {ticket["numero"] for ticket in corps["tickets_ouverts"]}
    assert "INC-1038" in numeros
    assert "INC-1034" in numeros
    assert all(incident["site_id"] == "CAS" for incident in corps["incidents"])
    assert any(incident["id"] == "PAN-001" for incident in corps["incidents"])
    assert all(incident["statut"] == "en_cours" for incident in corps["incidents"])


def test_equipements_utilisateur_voit_les_siens():
    reponse = client.get("/api/equipements", headers=_entetes("imane"))
    assert reponse.status_code == 200, reponse.text
    fiches = reponse.json()
    assert fiches
    assert all(fiche["utilisateur_id"] == "imane" for fiche in fiches)
    ids = {fiche["id"] for fiche in fiches}
    assert "EQ-001" in ids
    assert "EQ-003" not in ids


def test_equipements_technicien_et_admin_voient_tout():
    for identifiant in ("amal", "admin"):
        reponse = client.get("/api/equipements", headers=_entetes(identifiant))
        assert reponse.status_code == 200, reponse.text
        assert len(reponse.json()) >= 30


def test_equipements_sans_jeton():
    reponse = client.get("/api/equipements")
    assert reponse.status_code == 401
    assert reponse.json()["code"] == "ACCES_REFUSE"


def test_equipements_filtre_texte():
    reponse = client.get(
        "/api/equipements",
        headers=_entetes("admin"),
        params={"texte": "Imprimante 2e"},
    )
    assert reponse.status_code == 200, reponse.text
    ids = {fiche["id"] for fiche in reponse.json()}
    assert "EQ-003" in ids


def test_fiche_equipement_avec_logiciels():
    reponse = client.get("/api/equipements/EQ-001", headers=_entetes("imane"))
    assert reponse.status_code == 200, reponse.text
    fiche = reponse.json()
    assert fiche["id"] == "EQ-001"
    assert fiche["logiciels"]
    noms = {logiciel["nom"] for logiciel in fiche["logiciels"]}
    assert "Client VPN" in noms


def test_fiche_equipement_non_attribue():
    reponse = client.get("/api/equipements/EQ-003", headers=_entetes("imane"))
    assert reponse.status_code == 403
    assert reponse.json()["code"] == "EQUIPEMENT_NON_ATTRIBUE"


def test_fiche_equipement_inconnu():
    reponse = client.get("/api/equipements/EQ-999", headers=_entetes("admin"))
    assert reponse.status_code == 404
    assert reponse.json()["code"] == "EQUIPEMENT_INCONNU"


def test_fiche_equipement_technicien():
    reponse = client.get("/api/equipements/EQ-003", headers=_entetes("amal"))
    assert reponse.status_code == 200, reponse.text
    assert reponse.json()["id"] == "EQ-003"
    assert "logiciels" in reponse.json()


def test_creation_equipement_administrateur():
    reponse = client.post(
        "/api/equipements",
        headers=_entetes("admin"),
        json={
            "nom": "Portable test parc",
            "type": "portable",
            "systeme": "windows",
            "site_id": "CAS",
            "emplacement": "Stock test",
        },
    )
    assert reponse.status_code == 200, reponse.text
    fiche = reponse.json()
    assert fiche["nom"] == "Portable test parc"
    assert fiche["id"].startswith("EQ-")
    assert fiche["logiciels"] == []


def test_creation_equipement_refusee_utilisateur_et_technicien():
    payload = {
        "nom": "Interdit",
        "type": "portable",
        "systeme": "windows",
        "site_id": "CAS",
    }
    for identifiant in ("imane", "amal"):
        reponse = client.post("/api/equipements", headers=_entetes(identifiant), json=payload)
        assert reponse.status_code == 401
        assert reponse.json()["code"] == "ACCES_REFUSE"


def test_modification_et_attribution_administrateur():
    attribution = client.patch(
        "/api/equipements/EQ-027",
        headers=_entetes("admin"),
        json={"utilisateur_id": "imane", "etat": "degrade"},
    )
    assert attribution.status_code == 200, attribution.text
    assert attribution.json()["utilisateur_id"] == "imane"
    assert attribution.json()["etat"] == "degrade"

    detache = client.patch(
        "/api/equipements/EQ-027",
        headers=_entetes("admin"),
        json={"detacher_utilisateur": True, "etat": "operationnel"},
    )
    assert detache.status_code == 200, detache.text
    assert detache.json()["utilisateur_id"] is None
    assert detache.json()["etat"] == "operationnel"


def test_modification_equipement_refusee_utilisateur_et_technicien():
    for identifiant in ("imane", "amal"):
        reponse = client.patch(
            "/api/equipements/EQ-027",
            headers=_entetes(identifiant),
            json={"etat": "degrade"},
        )
        assert reponse.status_code == 401
        assert reponse.json()["code"] == "ACCES_REFUSE"


def test_services_lisibles_par_tous():
    for identifiant in ("imane", "amal", "admin"):
        reponse = client.get("/api/services", headers=_entetes(identifiant))
        assert reponse.status_code == 200, reponse.text
        assert len(reponse.json()) == 8
        ids = {service["id"] for service in reponse.json()}
        assert "SRV-VPN" in ids


def test_services_sans_jeton():
    reponse = client.get("/api/services")
    assert reponse.status_code == 401
    assert reponse.json()["code"] == "ACCES_REFUSE"


def test_modification_service_administrateur():
    reponse = client.patch(
        "/api/services/SRV-SAV",
        headers=_entetes("admin"),
        json={"etat": "degrade"},
    )
    assert reponse.status_code == 200, reponse.text
    assert reponse.json()["etat"] == "degrade"
    remise = client.patch(
        "/api/services/SRV-SAV",
        headers=_entetes("admin"),
        json={"etat": "operationnel"},
    )
    assert remise.status_code == 200, remise.text
    assert remise.json()["etat"] == "operationnel"


def test_modification_service_refusee_utilisateur_et_technicien():
    for identifiant in ("imane", "amal"):
        reponse = client.patch(
            "/api/services/SRV-SAV",
            headers=_entetes(identifiant),
            json={"etat": "degrade"},
        )
        assert reponse.status_code == 401
        assert reponse.json()["code"] == "ACCES_REFUSE"


def test_incidents_recherche_trois_roles():
    for identifiant in ("imane", "amal", "admin"):
        reponse = client.get("/api/incidents", headers=_entetes(identifiant))
        assert reponse.status_code == 200, reponse.text
        ids = {incident["id"] for incident in reponse.json()}
        assert "PAN-001" in ids
        assert "PAN-002" in ids


def test_incidents_filtre_service_site_periode():
    reponse = client.get(
        "/api/incidents",
        headers=_entetes("imane"),
        params={"service": "SRV-MSG", "site": "CAS", "depuis": 2},
    )
    assert reponse.status_code == 200, reponse.text
    ids = {incident["id"] for incident in reponse.json()}
    assert "PAN-001" in ids
    hors_site = client.get(
        "/api/incidents",
        headers=_entetes("imane"),
        params={"service": "SRV-MSG", "site": "RAB"},
    )
    assert hors_site.status_code == 200
    assert hors_site.json() == []


def test_incidents_sans_jeton():
    reponse = client.get("/api/incidents")
    assert reponse.status_code == 401
    assert reponse.json()["code"] == "ACCES_REFUSE"


def test_declaration_incident_technicien_puis_resolution():
    creation = client.post(
        "/api/incidents",
        headers=_entetes("amal"),
        json={"titre": "Sauvegarde Marrakech", "service_id": "SRV-SAV", "site_id": "MAR"},
    )
    assert creation.status_code == 200, creation.text
    incident = creation.json()
    assert incident["statut"] == "en_cours"
    assert incident["id"].startswith("PAN-")

    resolution = client.patch(
        f"/api/incidents/{incident['id']}",
        headers=_entetes("amal"),
        json={"statut": "resolu"},
    )
    assert resolution.status_code == 200, resolution.text
    assert resolution.json()["statut"] == "resolu"
    assert resolution.json()["fin"] is not None


def test_declaration_incident_administrateur():
    creation = client.post(
        "/api/incidents",
        headers=_entetes("admin"),
        json={"titre": "Comptes Rabat", "service_id": "SRV-CPT", "site_id": "RAB"},
    )
    assert creation.status_code == 200, creation.text
    incident_id = creation.json()["id"]
    resolution = client.patch(
        f"/api/incidents/{incident_id}",
        headers=_entetes("admin"),
        json={"statut": "resolu"},
    )
    assert resolution.status_code == 200, resolution.text


def test_declaration_et_resolution_refusees_utilisateur():
    creation = client.post(
        "/api/incidents",
        headers=_entetes("imane"),
        json={"titre": "Panne", "service_id": "SRV-SAV", "site_id": "CAS"},
    )
    assert creation.status_code == 401
    assert creation.json()["code"] == "ACCES_REFUSE"

    resolution = client.patch(
        "/api/incidents/PAN-001",
        headers=_entetes("imane"),
        json={"statut": "resolu"},
    )
    assert resolution.status_code == 401
    assert resolution.json()["code"] == "ACCES_REFUSE"


def test_signaler_incident_tous_roles():
    for identifiant in ("hind", "yanis", "admin"):
        reponse = client.post(
            "/api/incidents/PAN-002/signaler",
            headers=_entetes(identifiant),
        )
        assert reponse.status_code == 200, reponse.text
        assert reponse.json()["deja_signale"] is True
        assert reponse.json()["id"] == "PAN-002"


def test_signaler_incident_sans_jeton():
    reponse = client.post("/api/incidents/PAN-001/signaler")
    assert reponse.status_code == 401
    assert reponse.json()["code"] == "ACCES_REFUSE"
