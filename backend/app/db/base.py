"""Clase base declarativa para los modelos SQLAlchemy.

Centraliza la convención de naming para constraints e índices.
"""
from __future__ import annotations

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase


# Convención estándar para autogenerar nombres de índices/constraints
# (útil para Alembic y para asegurar portabilidad entre motores).
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Base declarativa común a todos los modelos ORM."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
