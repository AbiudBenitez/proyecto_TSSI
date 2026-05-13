"""Router: historial de predicciones."""
from __future__ import annotations

from datetime import timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.models.prediction import Prediction
from app.schemas.prediction import (
    PredictionDetailOut,
    PredictionListOut,
    PredictionOut,
)
from app.services import prediction_service


router = APIRouter(prefix="/predictions", tags=["predictions"])


def _to_out(p: Prediction) -> PredictionOut:
    created = p.created_at if p.created_at.tzinfo else p.created_at.replace(tzinfo=timezone.utc)
    return PredictionOut(
        id=p.id,
        document_id=p.document_id,
        category_code=p.category.code,
        category_name=p.category.name,
        confidence=p.confidence,
        probabilities=p.probabilities,
        model_version=p.model_version.version,
        created_at=created,
    )


def _to_detail(p: Prediction) -> PredictionDetailOut:
    created = p.created_at if p.created_at.tzinfo else p.created_at.replace(tzinfo=timezone.utc)
    return PredictionDetailOut(
        id=p.id,
        document_id=p.document_id,
        category_code=p.category.code,
        category_name=p.category.name,
        confidence=p.confidence,
        probabilities=p.probabilities,
        model_version=p.model_version.version,
        created_at=created,
        text=p.document.text,
        text_hash=p.document.text_hash,
        source=p.document.source,
    )


@router.get("", response_model=PredictionListOut)
def list_predictions(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
) -> PredictionListOut:
    """Lista paginada de predicciones (más recientes primero)."""
    items, total = prediction_service.list_predictions(db, limit=limit, offset=offset)
    return PredictionListOut(
        items=[_to_out(p) for p in items],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/{prediction_id}", response_model=PredictionDetailOut)
def get_prediction(prediction_id: str, db: Session = Depends(get_db)) -> PredictionDetailOut:
    """Detalle de una predicción por ID — incluye el texto original."""
    p = prediction_service.get_prediction(db, prediction_id)
    if p is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"error": "not_found", "message": "Predicción no encontrada."},
        )
    return _to_detail(p)
