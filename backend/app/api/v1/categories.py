"""Router: catálogo de categorías."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.category import CategoryOut
from app.services import category_service


router = APIRouter(prefix="/categories", tags=["categories"])


@router.get("", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)) -> list[CategoryOut]:
    """Lista las categorías soportadas por el clasificador."""
    return [CategoryOut.model_validate(c) for c in category_service.list_categories(db)]
