"""Moteur SQLAlchemy et session. Les modèles héritent de Base."""

from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from core.config import DATABASE_URL, RACINE

# Chemin absolu : le backend, le MCP et les scripts ne partagent pas toujours le même cwd.
_url = DATABASE_URL
CHEMIN_BASE: Path | None = None
if _url.startswith("sqlite:///"):
    relatif = _url.removeprefix("sqlite:///")
    chemin = Path(relatif)
    if not chemin.is_absolute():
        chemin = (RACINE / relatif).resolve()
    chemin.parent.mkdir(parents=True, exist_ok=True)
    CHEMIN_BASE = chemin
    _url = f"sqlite:///{chemin.as_posix()}"

# timeout : le backend et le serveur MCP attendent si l'autre processus tient le verrou.
engine = create_engine(
    _url,
    connect_args={"check_same_thread": False, "timeout": 30},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


@event.listens_for(engine, "connect")
def _configurer_sqlite(connexion, _record) -> None:
    curseur = connexion.cursor()
    curseur.execute("PRAGMA foreign_keys=ON")
    curseur.execute("PRAGMA journal_mode=WAL")
    curseur.execute("PRAGMA busy_timeout=30000")
    curseur.close()


class Base(DeclarativeBase):
    pass


def get_session() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
