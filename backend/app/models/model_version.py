"""Modelo ModelVersion — trazabilidad del modelo ML en producción."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import TYPE_CHECKING, Any

from sqlalchemy import Boolean, DateTime, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models._mixins import UUIDPKMixin

if TYPE_CHECKING:
    from app.models.prediction import Prediction


class ModelVersion(UUIDPKMixin, Base):
    __tablename__ = "model_versions"

    version: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    algorithm: Mapped[str] = mapped_column(String(128), nullable=False)
    artifact_path: Mapped[str] = mapped_column(String(512), nullable=False)
    metrics_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    trained_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    predictions: Mapped[list["Prediction"]] = relationship(back_populates="model_version")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<ModelVersion {self.version} active={self.is_active}>"
