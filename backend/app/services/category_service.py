"""Operaciones sobre Category."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.categories import CATEGORIES, CategoryDef
from app.models.category import Category


def seed_categories(db: Session) -> None:
    """Asegura que el catálogo canónico esté presente en BD. Idempotente."""
    existing = {c.code: c for c in db.scalars(select(Category)).all()}
    created = 0
    for cat in CATEGORIES:
        if cat.code in existing:
            # actualizamos nombre/descripción por si cambió
            row = existing[cat.code]
            row.name = cat.name
            row.description = cat.description
        else:
            db.add(Category(code=cat.code, name=cat.name, description=cat.description))
            created += 1
    db.commit()
    return None if created == 0 else None


def list_categories(db: Session) -> list[Category]:
    return list(db.scalars(select(Category).order_by(Category.id)).all())


def get_by_code(db: Session, code: str) -> Category | None:
    return db.scalar(select(Category).where(Category.code == code))


def get_canonical(code: str) -> CategoryDef | None:
    for c in CATEGORIES:
        if c.code == code:
            return c
    return None
