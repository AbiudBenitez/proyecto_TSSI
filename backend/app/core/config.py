"""Configuración central de la aplicación.

Usa `pydantic-settings` para cargar variables de entorno con tipado,
validación y valores por defecto sensatos. Una sola fuente de verdad
para toda la configuración del backend.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]        # .../backend
PROJECT_ROOT = BACKEND_DIR.parent                         # repo root


class Settings(BaseSettings):
    """Configuración global inmutable (singleton vía `get_settings()`)."""

    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ──
    app_name: str = Field(default="SI-CAD")
    app_env: Literal["development", "staging", "production"] = "development"
    app_debug: bool = True
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    # ── CORS ──
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://localhost:3000"]
    )

    # ── Base de datos ──
    database_url: str = Field(default="sqlite:///./sicad.sqlite3")

    # ── ML ──
    ml_artifacts_dir: Path = Field(
        default_factory=lambda: (PROJECT_ROOT / "ml-training" / "artifacts")
    )
    ml_active_model: str = "v1.0.0"
    ml_encoder_name: str = "paraphrase-multilingual-MiniLM-L12-v2"
    ml_max_input_chars: int = 50_000

    # ── Seguridad ──
    api_rate_limit_per_min: int = 120

    # ── Validadores ──
    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_csv(cls, v: str | list[str]) -> list[str]:
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",") if origin.strip()]
        return v

    @field_validator("ml_artifacts_dir", mode="before")
    @classmethod
    def _resolve_artifacts(cls, v: str | Path) -> Path:
        p = Path(v).expanduser()
        if not p.is_absolute():
            p = (PROJECT_ROOT / p).resolve()
        return p

    @property
    def is_prod(self) -> bool:
        return self.app_env == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Devuelve la configuración global cacheada."""
    return Settings()
