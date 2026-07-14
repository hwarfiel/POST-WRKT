"""Database engine, session factory, and declarative base.

Uses SQLAlchemy 2.x. The default engine points at a local SQLite file so the app
and its tests run with zero external infrastructure; in production
``DATABASE_URL`` points at PostgreSQL (with PostGIS + pg_trgm). Model modules
import :class:`Base`; request handlers depend on :func:`get_db`.
"""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings

settings = get_settings()

# SQLite needs check_same_thread disabled for FastAPI's threadpool handlers.
_connect_args = (
    {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
)

engine = create_engine(settings.database_url, connect_args=_connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Declarative base shared by every ORM model."""


def get_db() -> Iterator[Session]:
    """FastAPI dependency yielding a session that is always closed."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create tables from the ORM metadata.

    Convenient for local dev and tests. Production schema changes go through
    Alembic migrations instead (see ``alembic/``).
    """
    # Import models so they register on Base.metadata before create_all.
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
