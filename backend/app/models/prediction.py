"""Modelo Prediction — resultado de la clasificación."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any

from sqlalchemy import Float, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models._mixins import TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.category import Category
    from app.models.document import Document
    from app.models.model_version import ModelVersion


class Prediction(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "predictions"

    document_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("documents.id", ondelete="CASCADE"), index=True, nullable=False
    )
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("categories.id"), index=True, nullable=False
    )
    model_version_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("model_versions.id"), index=True, nullable=False
    )

    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    # Distribución completa de probabilidades {category_code: prob}
    probabilities: Mapped[dict[str, float] | None] = mapped_column(JSON, nullable=True)

    document: Mapped["Document"] = relationship(back_populates="predictions")
    category: Mapped["Category"] = relationship(back_populates="predictions")
    model_version: Mapped["ModelVersion"] = relationship(back_populates="predictions")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Prediction {self.id[:8]}… cat={self.category_id} conf={self.confidence:.2f}>"
