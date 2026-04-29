"""Modelo Document — texto ingresado por el usuario."""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models._mixins import TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.prediction import Prediction


class Document(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "documents"

    text: Mapped[str] = mapped_column(Text, nullable=False)
    # SHA-256 hex → 64 chars; se usa para deduplicación y cacheo.
    text_hash: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    # Origen del documento: "api", "web", "file", etc.
    source: Mapped[str] = mapped_column(String(32), default="api", nullable=False)

    predictions: Mapped[list["Prediction"]] = relationship(
        back_populates="document",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:  # pragma: no cover
        return f"<Document {self.id[:8]}… hash={self.text_hash[:8]}…>"
