"""Catálogo canónico de categorías SI-CAD (backend).

Debe mantenerse sincronizado con `ml-training/src/categories.py`.
Se separa aquí para que el backend no dependa del paquete de training
en tiempo de ejecución.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CategoryDef:
    code: str
    name: str
    description: str


CATEGORIES: tuple[CategoryDef, ...] = (
    CategoryDef(
        code="CONTABLE",
        name="Registro contable",
        description=(
            "Facturas, asientos contables, balances, estados financieros, "
            "notas de crédito/débito y documentos fiscales."
        ),
    ),
    CategoryDef(
        code="TECNICO",
        name="Reporte técnico",
        description=(
            "Reportes de ingeniería, especificaciones, manuales, análisis "
            "de rendimiento y documentación técnica de sistemas."
        ),
    ),
    CategoryDef(
        code="SOPORTE",
        name="Ticket de soporte",
        description=(
            "Tickets de mesa de ayuda, incidencias de usuarios, quejas, "
            "solicitudes de asistencia técnica y reportes de fallas."
        ),
    ),
    CategoryDef(
        code="ADMINISTRATIVO",
        name="Archivo administrativo",
        description=(
            "Oficios, memorandos, circulares, comunicados internos y "
            "correspondencia administrativa general."
        ),
    ),
)


CATEGORY_CODES: list[str] = [c.code for c in CATEGORIES]
CATEGORY_BY_CODE: dict[str, CategoryDef] = {c.code: c for c in CATEGORIES}
