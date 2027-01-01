"""Authentification. L'identité et le rôle viennent du jeton de session, puis sont rechargés en base."""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import APIRouter, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload

from core.base import get_session
from core.config import JWT_SECRET
from core.erreurs import ErreurMetier
from core.modeles import Utilisateur

router = APIRouter()
_bearer = HTTPBearer(auto_error=False)
DUREE_SESSION = timedelta(hours=8)


class DemandeConnexion(BaseModel):
    identifiant: str = Field(min_length=1)
    mot_de_passe: str = Field(min_length=1)


def _exiger_secret() -> str:
    if len(JWT_SECRET) < 32:
        raise ErreurMetier("ACCES_REFUSE", "Le secret de session n'est pas configuré.")
    return JWT_SECRET


def creer_jeton(utilisateur: Utilisateur) -> str:
    maintenant = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": utilisateur.id,
            "iss": "resolvit-backend",
            "iat": int(maintenant.timestamp()),
            "exp": int((maintenant + DUREE_SESSION).timestamp()),
        },
        _exiger_secret(),
        algorithm="HS256",
    )


def utilisateur_public(utilisateur: Utilisateur) -> dict:
    return {
        "id": utilisateur.id,
        "identifiant": utilisateur.identifiant,
        "nom": utilisateur.nom,
        "role": utilisateur.role.value,
        "site": utilisateur.site.nom,
        "teletravail": utilisateur.teletravail,
        "actif": utilisateur.actif is not False,
    }


def utilisateur_courant(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    session: Session = Depends(get_session),
) -> Utilisateur:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise ErreurMetier("ACCES_REFUSE", "Authentification requise.")
    try:
        payload = jwt.decode(
            credentials.credentials,
            _exiger_secret(),
            algorithms=["HS256"],
            issuer="resolvit-backend",
        )
    except jwt.PyJWTError as exc:
        raise ErreurMetier("ACCES_REFUSE", "Session invalide ou expirée.") from exc

    utilisateur_id = payload.get("sub")
    utilisateur = session.get(
        Utilisateur, utilisateur_id, options=[joinedload(Utilisateur.site)]
    )
    if utilisateur is None:
        raise ErreurMetier("ACCES_REFUSE", "Session invalide ou expirée.")
    if utilisateur.actif is False:
        raise ErreurMetier("ACCES_REFUSE", "Ce compte est désactivé.")
    return utilisateur


@router.post("/auth/login")
def login(demande: DemandeConnexion, session: Session = Depends(get_session)) -> dict:
    utilisateur = (
        session.query(Utilisateur)
        .options(joinedload(Utilisateur.site))
        .filter(Utilisateur.identifiant == demande.identifiant)
        .one_or_none()
    )
    if utilisateur is None or not bcrypt.checkpw(
        demande.mot_de_passe.encode("utf-8"),
        utilisateur.mot_de_passe_hash.encode("utf-8"),
    ):
        raise ErreurMetier("ACCES_REFUSE", "Identifiant ou mot de passe incorrect.")
    if utilisateur.actif is False:
        raise ErreurMetier("ACCES_REFUSE", "Ce compte est désactivé.")
    return {"jeton": creer_jeton(utilisateur), "utilisateur": utilisateur_public(utilisateur)}


@router.get("/auth/moi")
def moi(utilisateur: Utilisateur = Depends(utilisateur_courant)) -> dict:
    return utilisateur_public(utilisateur)
