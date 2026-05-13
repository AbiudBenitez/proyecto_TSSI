"""Orquesta la clasificación: ejecuta el modelo y persiste el resultado."""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.logging import get_logger
from app.ml.classifier import ClassifierService, PredictionResult
from app.models.category import Category
from app.models.document import Document
from app.models.model_version import ModelVersion
from app.models.prediction import Prediction
from app.services import category_service, model_version_service


log = get_logger(__name__)


class PredictionError(RuntimeError):
    """Error de dominio cuando no se puede completar la clasificación."""


def classify_and_persist(
    *,
    db: Session,
    classifier: ClassifierService,
    text: str,
    source: str = "api",
) -> Prediction:
    """Clasifica el texto, guarda Document + Prediction, y devuelve la Prediction."""
    if not classifier.is_loaded:
        raise PredictionError("El modelo no está cargado todavía.")

    try:
        result: PredictionResult = classifier.predict(text)
    except ValueError as exc:
        raise PredictionError(str(exc)) from exc

    category = category_service.get_by_code(db, result.category)
    if category is None:
        raise PredictionError(
            f"Categoría predicha '{result.category}' no existe en el catálogo. "
            "Re-ejecuta el seed de categorías."
        )

    model_row = model_version_service.get_by_version(db, result.model_version)
    if model_row is None:
        raise PredictionError(
            f"La versión de modelo '{result.model_version}' no está registrada en BD."
        )

    document = Document(
        text=text,
        text_hash=result.text_hash,
        source=source,
    )
    db.add(document)
    db.flush()  # asigna el id sin commit todavía

    prediction = Prediction(
        document_id=document.id,
        category_id=category.id,
        model_version_id=model_row.id,
        confidence=result.confidence,
        probabilities=result.probabilities,
    )
    db.add(prediction)
    db.commit()
    db.refresh(prediction)

    log.info(
        "prediction.created",
        prediction_id=prediction.id,
        category=result.category,
        confidence=round(result.confidence, 4),
        model_version=result.model_version,
    )
    return prediction


# ── Consultas ──


def list_predictions(
    db: Session,
    *,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Prediction], int]:
    """Devuelve (items, total) — paginado con eager-load de relaciones."""
    total = db.scalar(select(func.count(Prediction.id))) or 0
    stmt = (
        select(Prediction)
        .options(
            selectinload(Prediction.category),
            selectinload(Prediction.model_version),
        )
        .order_by(Prediction.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    items = list(db.scalars(stmt).all())
    return items, int(total)


def get_prediction(db: Session, prediction_id: str) -> Prediction | None:
    stmt = (
        select(Prediction)
        .where(Prediction.id == prediction_id)
        .options(
            selectinload(Prediction.category),
            selectinload(Prediction.model_version),
            selectinload(Prediction.document),
        )
    )
    return db.scalar(stmt)
