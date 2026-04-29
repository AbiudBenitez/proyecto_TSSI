"""Schemas de salida para Prediction."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class PredictionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    document_id: str
    category_code: str
    category_name: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    probabilities: dict[str, float] | None = None
    model_version: str
    created_at: datetime


class PredictionListOut(BaseModel):
    items: list[PredictionOut]
    total: int
    limit: int
    offset: int
