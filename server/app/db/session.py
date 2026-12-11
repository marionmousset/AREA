from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

# Pool de connexions vers Postgres, créé une seule fois ; pre_ping vérifie
# qu'une connexion est vivante avant de la réutiliser
engine = create_engine(str(get_settings().database_url), pool_pre_ping=True)
# Fabrique de sessions (une par requête) : rien n'est envoyé avant flush/commit, et
# les objets restent lisibles après le commit
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    # Ouvre une session pour la requête, le "with" la ferme toujours, même si la route plante
    with SessionLocal() as session:
        # FastAPI donne la session à la route et attend ici qu'elle ait fini
        yield session
