"""Inicialización y seed de la base de datos.

En producción real usaríamos Alembic; para el entorno académico/demo
este `create_all` es suficiente y mantiene el arranque en un solo paso.
"""
from __future__ import annotations

from app.core.logging import get_logger
from app.db.base import Base
from app.db.session import SessionLocal, engine
from app.models import Category, DatasetSample, Document, ModelVersion, Prediction  # noqa: F401
from app.services.category_service import seed_categories


log = get_logger(__name__)


def init_db() -> None:
    """Crea tablas (si no existen) y siembra el catálogo canónico."""
    log.info("db.init.start")
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_categories(db)
    log.info("db.init.done")
