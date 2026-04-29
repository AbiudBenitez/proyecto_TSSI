"""Motor y sesiones de SQLAlchemy.

Expone `engine`, `SessionLocal` y la dependencia FastAPI `get_db`.
"""
from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


def _create_engine() -> Engine:
    settings = get_settings()
    connect_args: dict = {}
    # SQLite requiere check_same_thread=False para usarse con FastAPI.
    if settings.database_url.startswith("sqlite"):
        connect_args["check_same_thread"] = False

    return create_engine(
        settings.database_url,
        echo=settings.app_debug and not settings.is_prod,
        future=True,
        pool_pre_ping=True,
        connect_args=connect_args,
    )


engine: Engine = _create_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def get_db() -> Iterator[Session]:
    """Dependencia FastAPI que abre/cierra una sesión por request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
