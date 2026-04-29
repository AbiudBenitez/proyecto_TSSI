"""Dependencias reutilizables para los routers FastAPI."""
from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.db.session import get_db  # re-export
from app.ml.classifier import ClassifierService


def get_classifier(request: Request) -> ClassifierService:
    """Recupera el servicio de clasificación cargado en el lifespan."""
    classifier: ClassifierService | None = getattr(request.app.state, "classifier", None)
    if classifier is None or not classifier.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "error": "model_not_ready",
                "message": (
                    "El modelo aún no está cargado. Entrena con "
                    "`python -m src.train` en ml-training/ y reinicia el servicio."
                ),
            },
        )
    return classifier


__all__ = ["get_db", "get_classifier", "Depends", "Session"]
