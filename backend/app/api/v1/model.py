"""Router: información del modelo activo."""
from __future__ import annotations

from datetime import timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.model_version import ModelVersionOut
from app.services import model_version_service


router = APIRouter(prefix="/model", tags=["model"])


@router.get("/active", response_model=ModelVersionOut)
def get_active_model(db: Session = Depends(get_db)) -> ModelVersionOut:
    """Información del modelo actualmente en producción."""
    row = model_version_service.get_active(db)
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "no_active_model", "message": "No hay modelo activo registrado."},
        )
    trained = row.trained_at if row.trained_at.tzinfo else row.trained_at.replace(tzinfo=timezone.utc)
    return ModelVersionOut(
        id=row.id,
        version=row.version,
        algorithm=row.algorithm,
        metrics=row.metrics_json,
        is_active=row.is_active,
        trained_at=trained,
    )
