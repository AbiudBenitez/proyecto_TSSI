"""Schemas del endpoint de clasificación."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ClassifyRequest(BaseModel):
    """Payload de entrada para `/classify`."""

    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(
        ...,
        min_length=1,
        max_length=50_000,
        description="Texto a clasificar. Debe tener al menos 1 carácter.",
    )


class ClassifyResponse(BaseModel):
    """Resultado de una clasificación."""

    prediction_id: str
    category: str = Field(..., description="Código de la categoría predicha.")
    category_name: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    probabilities: dict[str, float] = Field(
        ..., description="Distribución de probabilidades por categoría."
    )
    model_version: str
    processed_at: datetime
