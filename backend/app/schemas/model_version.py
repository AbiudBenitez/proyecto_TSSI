"""Schemas para ModelVersion."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class ModelVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    version: str
    algorithm: str
    metrics: dict[str, Any] | None = None
    is_active: bool
    trained_at: datetime
