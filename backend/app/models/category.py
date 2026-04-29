"""Modelo Category — catálogo de categorías soportadas."""
from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base

if TYPE_CHECKING:
    from app.models.dataset_sample import DatasetSample
    from app.models.prediction import Prediction


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    description: Mapped[str | None] = mapped_column(String(512), nullable=True)

    predictions: Mapped[list["Prediction"]] = relationship(back_populates="category")
    samples: Mapped[list["DatasetSample"]] = relationship(back_populates="category")

    def __repr__(self) -> str:  # pragma: no cover - representación
        return f"<Category {self.code}>"
