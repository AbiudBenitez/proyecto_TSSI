"""Agregador del router v1."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.categories import router as categories_router
from app.api.v1.classify import router as classify_router
from app.api.v1.model import router as model_router
from app.api.v1.predictions import router as predictions_router


router = APIRouter()
router.include_router(classify_router)
router.include_router(predictions_router)
router.include_router(categories_router)
router.include_router(model_router)

__all__ = ["router"]
