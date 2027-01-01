"""Base de démonstration isolée pour les règles de gestion."""

import pytest
from sqlalchemy import select

from core.base import SessionLocal
from core.modeles import Utilisateur
from scripts.init_db import initialiser


@pytest.fixture(scope="module")
def base_demo():
    initialiser(reset=True)
    yield


@pytest.fixture
def session(base_demo):
    with SessionLocal() as session:
        yield session


def charger(session, identifiant: str) -> Utilisateur:
    utilisateur = session.scalar(select(Utilisateur).where(Utilisateur.id == identifiant))
    assert utilisateur is not None
    return utilisateur
