"""Modelo DatasetSample — muestras etiquetadas para entrenamiento."""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models._mixins import TimestampMixin, UUIDPKMixin

if TYPE_CHECKING:
    from app.models.category import Category


class DatasetSample(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "dataset_samples"

    text: Mapped[str] = mapped_column(Text, nullable=False)
    category_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("categories.id"), index=True, nullable=False
    )
    # "train" | "val" | "test"
    split: Mapped[str] = mapped_column(String(16), default="train", nullable=False)
    source: Mapped[str] = mapped_column(String(64), default="synthetic", nullable=False)

    category: Mapped["Category"] = relationship(back_populates="samples")

    def __repr__(self) -> str:  # pragma: no cover
        return f"<DatasetSample {self.id[:8]}… split={self.split}>"
