"""Crée la base SQLite et les données de démonstration. python -m scripts.init_db [--reset]"""

from __future__ import annotations

import argparse
import gc
import time
from datetime import datetime, timedelta, timezone

import bcrypt
from sqlalchemy import func, inspect, select, text

from core.base import CHEMIN_BASE, Base, SessionLocal, engine
from core.modeles import (
    Categorie,
    Commentaire,
    Equipement,
    EquipementLogiciel,
    EtatService,
    HistoriqueTicket,
    Incident,
    Intervention,
    Logiciel,
    PersonneTouchee,
    Priorite,
    PrioriteMatrice,
    Role,
    Service,
    Site,
    StatutIncident,
    StatutTicket,
    Systeme,
    Ticket,
    Utilisateur,
)

MOT_DE_PASSE_DEMO = "ResolvIT-demo"


def _hash(mot_de_passe: str) -> str:
    return bcrypt.hashpw(mot_de_passe.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _utc(jours: int = 0, heures: int = 0) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=jours, hours=heures)


def _echeance(debut: datetime, heures: int) -> datetime:
    return debut + timedelta(hours=heures)


def _supprimer_fichier(chemin) -> None:
    # Sous Windows, SQLite lâche le fichier juste après la fin du processus MCP.
    for essai in range(20):
        try:
            chemin.unlink()
            return
        except PermissionError:
            if essai == 19:
                raise
            time.sleep(0.25)


def _supprimer_fichiers_base() -> None:
    if CHEMIN_BASE is None:
        return
    engine.dispose()
    gc.collect()
    for suffixe in ("", "-wal", "-shm"):
        chemin = CHEMIN_BASE.with_name(CHEMIN_BASE.name + suffixe) if suffixe else CHEMIN_BASE
        if chemin.exists():
            _supprimer_fichier(chemin)


def _base_deja_peuplee(session) -> bool:
    return (session.scalar(select(func.count()).select_from(Utilisateur)) or 0) > 0


def _peupler(session) -> None:
    sites = [
        Site(id="CAS", nom="Casablanca"),
        Site(id="RAB", nom="Rabat"),
        Site(id="MAR", nom="Marrakech"),
    ]
    session.add_all(sites)
    session.flush()

    comptes = [
        ("imane", "Imane", Role.utilisateur, "CAS", True),
        ("reda", "Reda", Role.utilisateur, "CAS", False),
        ("lina", "Lina", Role.utilisateur, "CAS", False),
        ("karim", "Karim", Role.utilisateur, "RAB", False),
        ("sara", "Sara", Role.utilisateur, "RAB", False),
        ("hind", "Hind", Role.utilisateur, "RAB", False),
        ("anas", "Anas", Role.utilisateur, "RAB", True),
        ("yassine", "Yassine", Role.utilisateur, "MAR", False),
        ("nour", "Nour", Role.utilisateur, "MAR", False),
        ("mehdi", "Mehdi", Role.utilisateur, "MAR", True),
        ("omar", "Omar", Role.utilisateur, "CAS", False),
        ("salma", "Salma", Role.utilisateur, "CAS", True),
        ("amal", "Amal", Role.technicien, "CAS", False),
        ("yanis", "Yanis", Role.technicien, "RAB", False),
        ("sofia", "Sofia", Role.technicien, "MAR", False),
        ("admin", "Nadia", Role.administrateur, "CAS", False),
    ]
    hash_demo = _hash(MOT_DE_PASSE_DEMO)
    for identifiant, nom, role, site_id, teletravail in comptes:
        session.add(
            Utilisateur(
                id=identifiant,
                identifiant=identifiant,
                nom=nom,
                mot_de_passe_hash=hash_demo,
                role=role,
                site_id=site_id,
                teletravail=teletravail,
                cree_le=_utc(jours=40),
            )
        )
    session.flush()

    services = [
        Service(id="SRV-VPN", nom="VPN", critique=True, etat=EtatService.operationnel),
        Service(id="SRV-WIFI", nom="Wi-Fi", critique=False, etat=EtatService.degrade),
        Service(id="SRV-MSG", nom="Messagerie", critique=True, etat=EtatService.en_panne),
        Service(id="SRV-IMP", nom="Impression", critique=False, etat=EtatService.operationnel),
        Service(id="SRV-CPT", nom="Comptes", critique=True, etat=EtatService.operationnel),
        Service(id="SRV-RES", nom="Réseau", critique=True, etat=EtatService.operationnel),
        Service(id="SRV-LOG", nom="Logiciels", critique=False, etat=EtatService.operationnel),
        Service(id="SRV-SAV", nom="Sauvegarde", critique=False, etat=EtatService.operationnel),
    ]
    session.add_all(services)
    session.flush()

    # 30 équipements : EQ-001 Imane, EQ-002 Lina, EQ-003 imprimante 2e étage Casablanca.
    fiches = [
        ("EQ-001", "Portable Imane", "portable", Systeme.windows, "CAS", "imane", "Télétravail"),
        ("EQ-002", "Portable Lina", "portable", Systeme.windows, "CAS", "lina", "Bureau 12"),
        ("EQ-003", "Imprimante 2e étage", "imprimante", Systeme.tous, "CAS", None, "2e étage"),
        ("EQ-004", "Portable Reda", "portable", Systeme.windows, "CAS", "reda", "Bureau 8"),
        ("EQ-005", "Portable Omar", "portable", Systeme.macos, "CAS", "omar", "Bureau 4"),
        ("EQ-006", "Portable Salma", "portable", Systeme.windows, "CAS", "salma", "Télétravail"),
        ("EQ-007", "Fixe accueil Casa", "fixe", Systeme.windows, "CAS", None, "Accueil"),
        ("EQ-008", "Imprimante RDC Casa", "imprimante", Systeme.tous, "CAS", None, "RDC"),
        ("EQ-009", "Portable Karim", "portable", Systeme.windows, "RAB", "karim", "Bureau 3"),
        ("EQ-010", "Portable Sara", "portable", Systeme.linux, "RAB", "sara", "Bureau 5"),
        ("EQ-011", "Portable Hind", "portable", Systeme.windows, "RAB", "hind", "Bureau 7"),
        ("EQ-012", "Portable Anas", "portable", Systeme.macos, "RAB", "anas", "Télétravail"),
        ("EQ-013", "Fixe salle Rabat", "fixe", Systeme.windows, "RAB", None, "Salle 1"),
        ("EQ-014", "Imprimante Rabat", "imprimante", Systeme.tous, "RAB", None, "1er étage"),
        ("EQ-015", "Portable Yassine", "portable", Systeme.windows, "MAR", "yassine", "Bureau 2"),
        ("EQ-016", "Portable Nour", "portable", Systeme.windows, "MAR", "nour", "Bureau 6"),
        ("EQ-017", "Portable Mehdi", "portable", Systeme.linux, "MAR", "mehdi", "Télétravail"),
        ("EQ-018", "Fixe accueil Marrakech", "fixe", Systeme.windows, "MAR", None, "Accueil"),
        ("EQ-019", "Imprimante Marrakech", "imprimante", Systeme.tous, "MAR", None, "RDC"),
        ("EQ-020", "Portable Amal", "portable", Systeme.windows, "CAS", "amal", "Support"),
        ("EQ-021", "Portable Yanis", "portable", Systeme.windows, "RAB", "yanis", "Support"),
        ("EQ-022", "Portable Sofia", "portable", Systeme.macos, "MAR", "sofia", "Support"),
        ("EQ-023", "Portable Nadia", "portable", Systeme.windows, "CAS", "admin", "Direction"),
        ("EQ-024", "Switch Casa", "reseau", Systeme.tous, "CAS", None, "Local technique"),
        ("EQ-025", "Switch Rabat", "reseau", Systeme.tous, "RAB", None, "Local technique"),
        ("EQ-026", "Switch Marrakech", "reseau", Systeme.tous, "MAR", None, "Local technique"),
        ("EQ-027", "Portable réserve Casa", "portable", Systeme.windows, "CAS", None, "Stock"),
        ("EQ-028", "Portable réserve Rabat", "portable", Systeme.windows, "RAB", None, "Stock"),
        ("EQ-029", "Portable réserve Marrakech", "portable", Systeme.macos, "MAR", None, "Stock"),
        ("EQ-030", "Écran salle Casa", "ecran", Systeme.tous, "CAS", None, "Salle réunion"),
    ]
    for identifiant, nom, type_eq, systeme, site_id, utilisateur_id, emplacement in fiches:
        session.add(
            Equipement(
                id=identifiant,
                nom=nom,
                type=type_eq,
                systeme=systeme,
                site_id=site_id,
                utilisateur_id=utilisateur_id,
                emplacement=emplacement,
                etat=EtatService.operationnel,
            )
        )
    session.flush()

    logiciels = [
        Logiciel(id="LOG-001", nom="Windows 11", version="23H2"),
        Logiciel(id="LOG-002", nom="Client VPN", version="5.1"),
        Logiciel(id="LOG-003", nom="Messagerie", version="2024.3"),
        Logiciel(id="LOG-004", nom="macOS", version="14.5"),
        Logiciel(id="LOG-005", nom="Ubuntu", version="24.04"),
    ]
    session.add_all(logiciels)
    session.flush()
    liaisons = [
        ("EQ-001", "LOG-001"),
        ("EQ-001", "LOG-002"),
        ("EQ-001", "LOG-003"),
        ("EQ-002", "LOG-001"),
        ("EQ-002", "LOG-003"),
        ("EQ-004", "LOG-001"),
        ("EQ-005", "LOG-004"),
        ("EQ-009", "LOG-001"),
        ("EQ-010", "LOG-005"),
    ]
    for equipement_id, logiciel_id in liaisons:
        session.add(EquipementLogiciel(equipement_id=equipement_id, logiciel_id=logiciel_id))
    session.flush()

    session.add_all(
        [
            PrioriteMatrice(score=2, priorite=Priorite.P4, echeance_heures=72),
            PrioriteMatrice(score=3, priorite=Priorite.P4, echeance_heures=72),
            PrioriteMatrice(score=4, priorite=Priorite.P3, echeance_heures=24),
            PrioriteMatrice(score=5, priorite=Priorite.P2, echeance_heures=8),
            PrioriteMatrice(score=6, priorite=Priorite.P1, echeance_heures=4),
            PrioriteMatrice(score=7, priorite=Priorite.P1, echeance_heures=4),
        ]
    )

    debut_msg = _utc(heures=5)
    debut_wifi = _utc(heures=3)
    session.add_all(
        [
            Incident(
                id="PAN-001",
                titre="Panne de messagerie à Casablanca",
                service_id="SRV-MSG",
                site_id="CAS",
                statut=StatutIncident.en_cours,
                debut=debut_msg,
            ),
            Incident(
                id="PAN-002",
                titre="Panne Wi-Fi à Rabat",
                service_id="SRV-WIFI",
                site_id="RAB",
                statut=StatutIncident.en_cours,
                debut=debut_wifi,
            ),
            Incident(
                id="PAN-003",
                titre="Lenteur réseau résolue à Marrakech",
                service_id="SRV-RES",
                site_id="MAR",
                statut=StatutIncident.resolu,
                debut=_utc(jours=6),
                fin=_utc(jours=5),
            ),
        ]
    )
    session.add_all(
        [
            PersonneTouchee(incident_id="PAN-001", utilisateur_id="imane", signale_le=debut_msg),
            PersonneTouchee(incident_id="PAN-001", utilisateur_id="lina", signale_le=_utc(heures=4)),
            PersonneTouchee(incident_id="PAN-002", utilisateur_id="karim", signale_le=debut_wifi),
            PersonneTouchee(incident_id="PAN-002", utilisateur_id="sara", signale_le=_utc(heures=2)),
        ]
    )

    # 25 tickets INC-1021 à INC-1045. Dates relatives au jour du lancement.
    tickets_spec = [
        ("INC-1021", "Compte bloqué", "Impossible de se connecter.", Categorie.compte, StatutTicket.ouvert, Priorite.P3, 1, 2, "omar", None, None, "SRV-CPT", None, 4, 0, None),
        ("INC-1022", "Outlook lent", "La messagerie met du temps à s'ouvrir.", Categorie.messagerie, StatutTicket.en_cours, Priorite.P3, 1, 2, "salma", "amal", "EQ-006", "SRV-MSG", None, 3, 0, None),
        ("INC-1023", "Imprimante RDC", "Bourrage papier.", Categorie.imprimante, StatutTicket.resolu, Priorite.P4, 2, 1, "hind", "yanis", "EQ-014", "SRV-IMP", None, 8, 0, None),
        ("INC-1024", "VPN macOS", "Le tunnel ne monte pas.", Categorie.vpn, StatutTicket.cloture, Priorite.P2, 1, 3, "omar", "amal", "EQ-005", "SRV-VPN", None, 12, 0, 10),
        ("INC-1025", "Wi-Fi salle", "Coupures en réunion.", Categorie.reseau, StatutTicket.ouvert, Priorite.P3, 2, 2, "yassine", None, "EQ-015", "SRV-WIFI", None, 2, 0, None),
        ("INC-1026", "Logiciel métier", "L'application refuse de démarrer.", Categorie.logiciel, StatutTicket.en_cours, Priorite.P2, 1, 3, "nour", "sofia", "EQ-016", "SRV-LOG", None, 1, 6, None),
        ("INC-1027", "Écran noir", "Le portable ne s'allume plus.", Categorie.materiel, StatutTicket.ouvert, Priorite.P2, 1, 3, "mehdi", None, "EQ-017", None, None, 1, 0, None),
        ("INC-1028", "Hameçonnage", "Message suspect reçu.", Categorie.securite, StatutTicket.en_cours, Priorite.P2, 1, 3, "sara", "yanis", "EQ-010", "SRV-MSG", None, 0, 10, None),
        ("INC-1029", "Partage réseau", "Dossier commun inaccessible.", Categorie.reseau, StatutTicket.rouvert, Priorite.P3, 2, 1, "anas", "yanis", "EQ-012", "SRV-RES", None, 9, 0, None),
        ("INC-1030", "Wi-Fi instable", "Le Wi-Fi du bureau coupe souvent.", Categorie.reseau, StatutTicket.cloture, Priorite.P4, 1, 1, "reda", "amal", "EQ-004", "SRV-WIFI", None, 22, 0, 20),
        ("INC-1031", "Mot de passe oublié", "Réinitialisation demandée.", Categorie.compte, StatutTicket.cloture, Priorite.P4, 1, 1, "lina", "amal", "EQ-002", "SRV-CPT", None, 15, 0, 14),
        ("INC-1032", "Sauvegarde", "La sauvegarde nocturne a échoué.", Categorie.logiciel, StatutTicket.resolu, Priorite.P3, 2, 2, "admin", "amal", "EQ-023", "SRV-SAV", None, 6, 0, None),
        ("INC-1033", "Casque audio", "Pas de son en visio.", Categorie.materiel, StatutTicket.ouvert, Priorite.P4, 1, 1, "karim", None, "EQ-009", None, None, 1, 3, None),
        ("INC-1034", "Messagerie Casa", "Boîte inaccessible depuis ce matin.", Categorie.messagerie, StatutTicket.en_cours, Priorite.P1, 3, 3, "imane", "amal", "EQ-001", "SRV-MSG", "PAN-001", 0, 5, None),
        ("INC-1035", "Wi-Fi Rabat", "Plus de réseau sans fil à l'étage.", Categorie.reseau, StatutTicket.en_cours, Priorite.P2, 2, 3, "karim", "yanis", "EQ-009", "SRV-WIFI", "PAN-002", 0, 3, None),
        ("INC-1036", "Installation suite", "Besoin d'un logiciel de dessin.", Categorie.logiciel, StatutTicket.ouvert, Priorite.P4, 1, 1, "hind", None, "EQ-011", "SRV-LOG", None, 0, 8, None),
        ("INC-1037", "Badge", "Le badge n'ouvre plus la porte.", Categorie.compte, StatutTicket.resolu, Priorite.P3, 1, 2, "yassine", "sofia", None, "SRV-CPT", None, 4, 0, None),
        ("INC-1038", "VPN intermittent", "Le VPN se coupe plusieurs fois par jour.", Categorie.vpn, StatutTicket.en_cours, Priorite.P2, 1, 3, "imane", "amal", "EQ-001", "SRV-VPN", None, 0, 7, None),
        ("INC-1039", "Imprimante Marrakech", "Plus de toner.", Categorie.imprimante, StatutTicket.ouvert, Priorite.P4, 2, 1, "nour", None, "EQ-019", "SRV-IMP", None, 0, 2, None),
        ("INC-1040", "Mise à jour", "Échec de mise à jour système.", Categorie.logiciel, StatutTicket.cloture, Priorite.P3, 1, 2, "salma", "amal", "EQ-006", "SRV-LOG", None, 11, 0, 9),
        ("INC-1041", "Câble réseau", "Prise murale inactive.", Categorie.reseau, StatutTicket.resolu, Priorite.P3, 1, 2, "mehdi", "sofia", "EQ-017", "SRV-RES", None, 7, 0, None),
        ("INC-1042", "Wi-Fi portable", "Le Wi-Fi du portable de Reda ne se reconnecte plus.", Categorie.reseau, StatutTicket.cloture, Priorite.P3, 1, 2, "reda", "amal", "EQ-004", "SRV-WIFI", None, 2, 0, 1),
        ("INC-1043", "Double écran", "Le second écran n'est plus détecté.", Categorie.materiel, StatutTicket.ouvert, Priorite.P4, 1, 1, "omar", None, "EQ-005", None, None, 0, 4, None),
        ("INC-1044", "Droits dossier", "Accès refusé au dossier paie.", Categorie.compte, StatutTicket.en_cours, Priorite.P2, 1, 3, "sara", "yanis", "EQ-010", "SRV-CPT", None, 1, 0, None),
        ("INC-1045", "Lenteur générale", "Le poste met plusieurs minutes à démarrer.", Categorie.materiel, StatutTicket.ouvert, Priorite.P3, 1, 2, "lina", None, "EQ-002", None, None, 0, 1, None),
    ]

    heures_par_priorite = {Priorite.P1: 4, Priorite.P2: 8, Priorite.P3: 24, Priorite.P4: 72}

    for (
        numero,
        titre,
        description,
        categorie,
        statut,
        priorite,
        impact,
        urgence,
        demandeur,
        tech,
        equipement,
        service,
        incident,
        jours,
        heures,
        cloture_jours,
    ) in tickets_spec:
        cree_le = _utc(jours=jours, heures=heures)
        cloture_le = _utc(jours=cloture_jours) if cloture_jours is not None else None
        session.add(
            Ticket(
                numero=numero,
                titre=titre,
                description=description,
                categorie=categorie,
                statut=statut,
                priorite=priorite,
                impact=impact,
                urgence=urgence,
                demandeur_id=demandeur,
                technicien_id=tech,
                equipement_id=equipement,
                service_id=service,
                incident_id=incident,
                cree_le=cree_le,
                echeance=_echeance(cree_le, heures_par_priorite[priorite]),
                cloture_le=cloture_le,
            )
        )
        session.add(
            HistoriqueTicket(
                ticket_numero=numero,
                auteur_id=demandeur,
                action="creation",
                nouveau_statut=StatutTicket.ouvert.value,
                commentaire="Ticket créé.",
                cree_le=cree_le,
            )
        )
        if statut != StatutTicket.ouvert:
            session.add(
                HistoriqueTicket(
                    ticket_numero=numero,
                    auteur_id=tech or demandeur,
                    action="statut",
                    ancien_statut=StatutTicket.ouvert.value,
                    nouveau_statut=statut.value,
                    commentaire="Mise à jour de démonstration.",
                    cree_le=cloture_le or _utc(jours=max(jours - 1, 0)),
                )
            )

    session.add(
        Intervention(
            ticket_numero="INC-1038",
            technicien_id="amal",
            compte_rendu="Contrôle du client VPN, incident toujours en cours.",
            cree_le=_utc(heures=2),
        )
    )
    session.add(
        Commentaire(
            ticket_numero="INC-1042",
            auteur_id="reda",
            texte="Le problème est revenu après la clôture précédente.",
            cree_le=_utc(jours=2),
        )
    )
    session.add(
        Commentaire(
            ticket_numero="INC-1030",
            auteur_id="reda",
            texte="Ticket clôturé après intervention.",
            cree_le=_utc(jours=20),
        )
    )


def _afficher_comptes(session) -> None:
    print("Comptes de démonstration (mot de passe : ResolvIT-demo) :")
    utilisateurs = session.scalars(
        select(Utilisateur).order_by(Utilisateur.role, Utilisateur.identifiant)
    )
    for utilisateur in utilisateurs:
        print(f"  {utilisateur.identifiant:12} {utilisateur.role.value:16} {utilisateur.nom}")


def _assurer_colonne_actif() -> None:
    colonnes = {colonne["name"] for colonne in inspect(engine).get_columns("utilisateurs")}
    if "actif" in colonnes:
        return
    with engine.begin() as connexion:
        connexion.execute(text("ALTER TABLE utilisateurs ADD COLUMN actif BOOLEAN DEFAULT 1 NOT NULL"))


def initialiser(reset: bool = False) -> None:
    if reset:
        _supprimer_fichiers_base()

    Base.metadata.create_all(engine)
    _assurer_colonne_actif()

    with SessionLocal() as session:
        if _base_deja_peuplee(session):
            print("La base existe déjà : aucune donnée n'a été modifiée.")
            _afficher_comptes(session)
            return
        _peupler(session)
        session.commit()
        print("Base initialisée.")
        _afficher_comptes(session)


def main() -> None:
    parser = argparse.ArgumentParser(description="Crée la base ResolvIT.")
    parser.add_argument("--reset", action="store_true", help="Repartir de zéro.")
    args = parser.parse_args()
    initialiser(reset=args.reset)


if __name__ == "__main__":
    main()
