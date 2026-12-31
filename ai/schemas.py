"""Contrats Pydantic entre le backend et le module ai (section 6)."""

from typing import Literal

from pydantic import BaseModel


class ContexteUtilisateur(BaseModel):
    id: str
    nom: str
    role: Literal["utilisateur", "technicien", "administrateur"]
    site: str
    jeton_mcp: str  # ne jamais journaliser


class Source(BaseModel):
    document_id: str
    titre: str
    version: str
    etape: str | None
    extrait: str


class AppelOutil(BaseModel):
    nom: str
    parametres: dict
    resultat: str  # résumé lisible
    succes: bool
    duree_ms: int


class Confirmation(BaseModel):
    id: str
    operation: str
    resume: str  # phrase affichée à l'utilisateur
    parametres: dict


class ReponseAgent(BaseModel):
    message: str
    sources: list[Source] = []
    outils: list[AppelOutil] = []
    confirmation: Confirmation | None = None


class MetaDocument(BaseModel):
    document_id: str
    titre: str
    type: str
    categorie: str
    systeme: str
    version: str
    statut: str
