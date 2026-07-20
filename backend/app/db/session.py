"""Engine + session factory."""
from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import settings
from app.db.base import Base


def _is_sqlite() -> bool:
    return settings.database_url.startswith("sqlite")


if _is_sqlite():
    engine = create_engine(
        settings.database_url,
        connect_args={"check_same_thread": False},
        future=True,
    )
else:
    engine = create_engine(
        settings.database_url,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=20,
        future=True,
    )

SessionLocal = sessionmaker(
    bind=engine, autocommit=False, autoflush=False, expire_on_commit=False, class_=Session
)


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency: yields a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create PostGIS extension + all tables (used as fallback if Alembic unavailable).

    On SQLite (test mode), GeoAlchemy Geometry columns fall back to TEXT
    (WKT storage) because Spatialite isn't available — see base.py.
    """
    from sqlalchemy import text  # noqa: WPS433

    if not _is_sqlite():
        with engine.begin() as conn:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis_topology"))
    Base.metadata.create_all(bind=engine)
