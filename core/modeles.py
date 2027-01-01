"""Modèles SQLAlchemy 2. Énumérations de la section 2, dates en UTC."""

from datetime import datetime, timezone
from enum import StrEnum

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from core.base import Base


def maintenant_utc() -> datetime:
    return datetime.now(timezone.utc)


class Role(StrEnum):
    utilisateur = "utilisateur"
    technicien = "technicien"
    administrateur = "administrateur"


class StatutTicket(StrEnum):
    ouvert = "ouvert"
    en_cours = "en_cours"
    resolu = "resolu"
    cloture = "cloture"
    rouvert = "rouvert"


class Priorite(StrEnum):
    P1 = "P1"
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"


class Categorie(StrEnum):
    reseau = "reseau"
    vpn = "vpn"
    messagerie = "messagerie"
    imprimante = "imprimante"
    compte = "compte"
    logiciel = "logiciel"
    materiel = "materiel"
    securite = "securite"


class EtatService(StrEnum):
    operationnel = "operationnel"
    degrade = "degrade"
    en_panne = "en_panne"


class StatutIncident(StrEnum):
    en_cours = "en_cours"
    resolu = "resolu"


class StatutDocument(StrEnum):
    propose = "propose"
    actif = "actif"
    obsolete = "obsolete"


class Systeme(StrEnum):
    windows = "windows"
    macos = "macos"
    linux = "linux"
    tous = "tous"


def _enum(enum_cls: type[StrEnum]):
    return Enum(enum_cls, native_enum=False, values_callable=lambda e: [m.value for m in e])


class Site(Base):
    __tablename__ = "sites"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    nom: Mapped[str] = mapped_column(String(80), unique=True)

    utilisateurs: Mapped[list["Utilisateur"]] = relationship(back_populates="site")
    equipements: Mapped[list["Equipement"]] = relationship(back_populates="site")
    incidents: Mapped[list["Incident"]] = relationship(back_populates="site")


class Utilisateur(Base):
    __tablename__ = "utilisateurs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    identifiant: Mapped[str] = mapped_column(String(64), unique=True)
    nom: Mapped[str] = mapped_column(String(120))
    mot_de_passe_hash: Mapped[str] = mapped_column(String(128))
    role: Mapped[Role] = mapped_column(_enum(Role))
    site_id: Mapped[str] = mapped_column(ForeignKey("sites.id"))
    teletravail: Mapped[bool] = mapped_column(Boolean, default=False)
    actif: Mapped[bool] = mapped_column(Boolean, default=True)
    cree_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=maintenant_utc)

    site: Mapped[Site] = relationship(back_populates="utilisateurs")
    equipements: Mapped[list["Equipement"]] = relationship(back_populates="utilisateur")
    tickets: Mapped[list["Ticket"]] = relationship(
        back_populates="demandeur", foreign_keys="Ticket.demandeur_id"
    )


class Service(Base):
    __tablename__ = "services"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    nom: Mapped[str] = mapped_column(String(80), unique=True)
    critique: Mapped[bool] = mapped_column(Boolean, default=False)
    etat: Mapped[EtatService] = mapped_column(_enum(EtatService))

    incidents: Mapped[list["Incident"]] = relationship(back_populates="service")
    tickets: Mapped[list["Ticket"]] = relationship(back_populates="service")


class Equipement(Base):
    __tablename__ = "equipements"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    nom: Mapped[str] = mapped_column(String(120))
    type: Mapped[str] = mapped_column(String(40))
    systeme: Mapped[Systeme] = mapped_column(_enum(Systeme))
    site_id: Mapped[str] = mapped_column(ForeignKey("sites.id"))
    utilisateur_id: Mapped[str | None] = mapped_column(ForeignKey("utilisateurs.id"))
    emplacement: Mapped[str | None] = mapped_column(String(80))
    etat: Mapped[EtatService] = mapped_column(_enum(EtatService), default=EtatService.operationnel)

    site: Mapped[Site] = relationship(back_populates="equipements")
    utilisateur: Mapped[Utilisateur | None] = relationship(back_populates="equipements")
    logiciels: Mapped[list["Logiciel"]] = relationship(
        secondary="equipements_logiciels", back_populates="equipements"
    )
    tickets: Mapped[list["Ticket"]] = relationship(back_populates="equipement")


class Logiciel(Base):
    __tablename__ = "logiciels"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    nom: Mapped[str] = mapped_column(String(80))
    version: Mapped[str] = mapped_column(String(40))

    equipements: Mapped[list[Equipement]] = relationship(
        secondary="equipements_logiciels", back_populates="logiciels"
    )


class EquipementLogiciel(Base):
    __tablename__ = "equipements_logiciels"
    __table_args__ = (UniqueConstraint("equipement_id", "logiciel_id"),)

    equipement_id: Mapped[str] = mapped_column(ForeignKey("equipements.id"), primary_key=True)
    logiciel_id: Mapped[str] = mapped_column(ForeignKey("logiciels.id"), primary_key=True)


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[str] = mapped_column(String(16), primary_key=True)
    titre: Mapped[str] = mapped_column(String(160))
    service_id: Mapped[str] = mapped_column(ForeignKey("services.id"))
    site_id: Mapped[str] = mapped_column(ForeignKey("sites.id"))
    statut: Mapped[StatutIncident] = mapped_column(_enum(StatutIncident))
    debut: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    fin: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    service: Mapped[Service] = relationship(back_populates="incidents")
    site: Mapped[Site] = relationship(back_populates="incidents")
    personnes: Mapped[list["PersonneTouchee"]] = relationship(back_populates="incident")


class PersonneTouchee(Base):
    __tablename__ = "personnes_touchees"
    __table_args__ = (UniqueConstraint("incident_id", "utilisateur_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_id: Mapped[str] = mapped_column(ForeignKey("incidents.id"))
    utilisateur_id: Mapped[str] = mapped_column(ForeignKey("utilisateurs.id"))
    signale_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=maintenant_utc)

    incident: Mapped[Incident] = relationship(back_populates="personnes")
    utilisateur: Mapped[Utilisateur] = relationship()


class Ticket(Base):
    __tablename__ = "tickets"

    numero: Mapped[str] = mapped_column(String(16), primary_key=True)
    titre: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)
    categorie: Mapped[Categorie] = mapped_column(_enum(Categorie))
    statut: Mapped[StatutTicket] = mapped_column(_enum(StatutTicket))
    priorite: Mapped[Priorite] = mapped_column(_enum(Priorite))
    impact: Mapped[int] = mapped_column(Integer)
    urgence: Mapped[int] = mapped_column(Integer)
    demandeur_id: Mapped[str] = mapped_column(ForeignKey("utilisateurs.id"))
    technicien_id: Mapped[str | None] = mapped_column(ForeignKey("utilisateurs.id"))
    equipement_id: Mapped[str | None] = mapped_column(ForeignKey("equipements.id"))
    service_id: Mapped[str | None] = mapped_column(ForeignKey("services.id"))
    incident_id: Mapped[str | None] = mapped_column(ForeignKey("incidents.id"))
    cree_le: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    echeance: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    cloture_le: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    demandeur: Mapped[Utilisateur] = relationship(
        back_populates="tickets", foreign_keys=[demandeur_id]
    )
    technicien: Mapped[Utilisateur | None] = relationship(foreign_keys=[technicien_id])
    equipement: Mapped[Equipement | None] = relationship(back_populates="tickets")
    service: Mapped[Service | None] = relationship(back_populates="tickets")
    historique: Mapped[list["HistoriqueTicket"]] = relationship(back_populates="ticket")
    interventions: Mapped[list["Intervention"]] = relationship(back_populates="ticket")
    commentaires: Mapped[list["Commentaire"]] = relationship(back_populates="ticket")


class HistoriqueTicket(Base):
    __tablename__ = "historique_tickets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_numero: Mapped[str] = mapped_column(ForeignKey("tickets.numero"))
    auteur_id: Mapped[str] = mapped_column(ForeignKey("utilisateurs.id"))
    action: Mapped[str] = mapped_column(String(40))
    ancien_statut: Mapped[str | None] = mapped_column(String(20))
    nouveau_statut: Mapped[str | None] = mapped_column(String(20))
    commentaire: Mapped[str | None] = mapped_column(Text)
    cree_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=maintenant_utc)

    ticket: Mapped[Ticket] = relationship(back_populates="historique")
    auteur: Mapped[Utilisateur] = relationship()


class Intervention(Base):
    __tablename__ = "interventions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_numero: Mapped[str] = mapped_column(ForeignKey("tickets.numero"))
    technicien_id: Mapped[str] = mapped_column(ForeignKey("utilisateurs.id"))
    compte_rendu: Mapped[str] = mapped_column(Text)
    cree_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=maintenant_utc)

    ticket: Mapped[Ticket] = relationship(back_populates="interventions")
    technicien: Mapped[Utilisateur] = relationship()


class Commentaire(Base):
    __tablename__ = "commentaires"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    ticket_numero: Mapped[str] = mapped_column(ForeignKey("tickets.numero"))
    auteur_id: Mapped[str] = mapped_column(ForeignKey("utilisateurs.id"))
    texte: Mapped[str] = mapped_column(Text)
    cree_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=maintenant_utc)

    ticket: Mapped[Ticket] = relationship(back_populates="commentaires")
    auteur: Mapped[Utilisateur] = relationship()


class PrioriteMatrice(Base):
    __tablename__ = "priorites"

    score: Mapped[int] = mapped_column(Integer, primary_key=True)
    priorite: Mapped[Priorite] = mapped_column(_enum(Priorite))
    echeance_heures: Mapped[int] = mapped_column(Integer)


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    utilisateur_id: Mapped[str] = mapped_column(ForeignKey("utilisateurs.id"))
    cree_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=maintenant_utc)

    utilisateur: Mapped[Utilisateur] = relationship()
    messages: Mapped[list["Message"]] = relationship(back_populates="conversation")
    operations: Mapped[list["OperationAgent"]] = relationship(back_populates="conversation")


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id"))
    role: Mapped[str] = mapped_column(String(20))
    contenu: Mapped[str] = mapped_column(Text)
    sources_json: Mapped[str | None] = mapped_column(Text)
    cree_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=maintenant_utc)

    conversation: Mapped[Conversation] = relationship(back_populates="messages")


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    titre: Mapped[str] = mapped_column(String(160))
    type: Mapped[str] = mapped_column(String(40))
    categorie: Mapped[str] = mapped_column(String(40))
    systeme: Mapped[Systeme] = mapped_column(_enum(Systeme))
    version: Mapped[str] = mapped_column(String(20))
    statut: Mapped[StatutDocument] = mapped_column(_enum(StatutDocument))
    format: Mapped[str] = mapped_column(String(8))
    chemin: Mapped[str | None] = mapped_column(String(255))
    propose_par_id: Mapped[str | None] = mapped_column(ForeignKey("utilisateurs.id"))
    cree_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=maintenant_utc)

    metadonnees: Mapped[list["MetadonneeDocument"]] = relationship(back_populates="document")


class MetadonneeDocument(Base):
    __tablename__ = "metadonnees_documents"
    __table_args__ = (UniqueConstraint("document_id", "cle"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    document_id: Mapped[str] = mapped_column(ForeignKey("documents.id"))
    cle: Mapped[str] = mapped_column(String(40))
    valeur: Mapped[str] = mapped_column(String(255))

    document: Mapped[Document] = relationship(back_populates="metadonnees")


class OperationAgent(Base):
    __tablename__ = "operations_agent"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    conversation_id: Mapped[str] = mapped_column(ForeignKey("conversations.id"))
    utilisateur_id: Mapped[str] = mapped_column(ForeignKey("utilisateurs.id"))
    nom_outil: Mapped[str] = mapped_column(String(80))
    parametres_json: Mapped[str] = mapped_column(Text)
    resultat: Mapped[str] = mapped_column(Text)
    succes: Mapped[bool] = mapped_column(Boolean)
    duree_ms: Mapped[int] = mapped_column(Integer)
    confirmation_id: Mapped[str | None] = mapped_column(String(36))
    cree_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=maintenant_utc)

    conversation: Mapped[Conversation] = relationship(back_populates="operations")
    utilisateur: Mapped[Utilisateur] = relationship()
