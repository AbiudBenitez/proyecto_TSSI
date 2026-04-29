"""Router: clasificación de documentos (texto o archivo)."""
from __future__ import annotations

from datetime import timezone

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_classifier, get_db
from app.core.config import get_settings
from app.ml.classifier import ClassifierService
from app.schemas.classify import ClassifyRequest, ClassifyResponse
from app.schemas.common import ErrorResponse
from app.services import prediction_service
from app.services.prediction_service import PredictionError


router = APIRouter(prefix="/classify", tags=["classify"])


def _to_response(prediction) -> ClassifyResponse:
    created_at = prediction.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return ClassifyResponse(
        prediction_id=prediction.id,
        category=prediction.category.code,
        category_name=prediction.category.name,
        confidence=prediction.confidence,
        probabilities=prediction.probabilities or {},
        model_version=prediction.model_version.version,
        processed_at=created_at,
    )


@router.post(
    "",
    response_model=ClassifyResponse,
    responses={
        422: {"model": ErrorResponse, "description": "Entrada inválida."},
        503: {"model": ErrorResponse, "description": "Modelo no cargado."},
    },
)
def classify_text(
    payload: ClassifyRequest,
    db: Session = Depends(get_db),
    classifier: ClassifierService = Depends(get_classifier),
) -> ClassifyResponse:
    """Clasifica un texto plano y persiste la predicción."""
    try:
        prediction = prediction_service.classify_and_persist(
            db=db,
            classifier=classifier,
            text=payload.text,
            source="api",
        )
    except PredictionError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "prediction_error", "message": str(exc)},
        ) from exc
    return _to_response(prediction)


@router.post(
    "/file",
    response_model=ClassifyResponse,
    responses={
        413: {"model": ErrorResponse, "description": "Archivo demasiado grande."},
        415: {"model": ErrorResponse, "description": "Tipo de archivo no soportado."},
        422: {"model": ErrorResponse, "description": "Entrada inválida."},
        503: {"model": ErrorResponse, "description": "Modelo no cargado."},
    },
)
async def classify_file(
    file: UploadFile = File(..., description="Archivo de texto (.txt o .md)"),
    db: Session = Depends(get_db),
    classifier: ClassifierService = Depends(get_classifier),
) -> ClassifyResponse:
    """Clasifica el contenido de un archivo subido (.txt / .md)."""
    settings = get_settings()

    # Validación de tipo por extensión (MIME puede ser inconsistente).
    name = (file.filename or "").lower()
    if not (name.endswith(".txt") or name.endswith(".md")):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail={
                "error": "unsupported_type",
                "message": "Solo se aceptan archivos .txt o .md.",
            },
        )

    raw = await file.read()
    if len(raw) > settings.ml_max_input_chars * 4:  # margen por UTF-8
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail={
                "error": "file_too_large",
                "message": f"Archivo mayor al máximo permitido ({settings.ml_max_input_chars} chars).",
            },
        )

    try:
        text = raw.decode("utf-8", errors="replace")
    except Exception as exc:  # pragma: no cover - defensivo
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "invalid_encoding", "message": "No se pudo decodificar como UTF-8."},
        ) from exc

    try:
        prediction = prediction_service.classify_and_persist(
            db=db,
            classifier=classifier,
            text=text,
            source="file",
        )
    except PredictionError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "prediction_error", "message": str(exc)},
        ) from exc
    return _to_response(prediction)
