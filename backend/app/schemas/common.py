"""Schemas genéricos (errores, health)."""
from __future__ import annotations

from pydantic import BaseModel, Field


class ErrorResponse(BaseModel):
    """Estructura uniforme para errores de la API."""

    error: str = Field(..., description="Código del error (ej. 'invalid_input').")
    message: str = Field(..., description="Mensaje legible en español.")
    details: dict | None = Field(default=None, description="Detalles adicionales opcionales.")


class HealthResponse(BaseModel):
    """Respuesta del health-check."""

    status: str = Field(default="ok")
    app_name: str
    app_env: str
    model_loaded: bool
    model_version: str | None = None
