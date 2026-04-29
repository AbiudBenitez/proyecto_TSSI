"""Registro y consulta de ModelVersion."""
from __future__ import annotations

import json
from pathlib import Path

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.model_version import ModelVersion


log = get_logger(__name__)


def ensure_active_model_version(
    db: Session,
    *,
    version: str,
    algorithm: str,
    artifact_path: Path,
) -> ModelVersion:
    """Registra la versión activa y desactiva las demás. Idempotente."""
    # Cargar métricas si existen junto al artefacto.
    metrics_path = artifact_path.with_name(f"{version}_metrics.json")
    metrics: dict | None = None
    if metrics_path.exists():
        try:
            metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            log.warning("model_version.metrics_unreadable", path=str(metrics_path))

    # Marcar todas como inactivas, después activar la indicada.
    db.execute(update(ModelVersion).values(is_active=False))

    row = db.scalar(select(ModelVersion).where(ModelVersion.version == version))
    if row is None:
        row = ModelVersion(
            version=version,
            algorithm=algorithm,
            artifact_path=str(artifact_path),
            metrics_json=metrics,
            is_active=True,
        )
        db.add(row)
    else:
        row.algorithm = algorithm
        row.artifact_path = str(artifact_path)
        if metrics is not None:
            row.metrics_json = metrics
        row.is_active = True

    db.commit()
    db.refresh(row)
    log.info("model_version.active", version=version)
    return row


def get_active(db: Session) -> ModelVersion | None:
    return db.scalar(select(ModelVersion).where(ModelVersion.is_active.is_(True)))


def get_by_version(db: Session, version: str) -> ModelVersion | None:
    return db.scalar(select(ModelVersion).where(ModelVersion.version == version))
