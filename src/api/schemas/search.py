"""Schémas Pydantic pour les recherches"""
from pydantic import BaseModel, Field
from typing import List, Optional
from uuid import UUID
from datetime import datetime
from src.database.models import SearchStatus


class SearchCreate(BaseModel):
    """Schéma pour créer une nouvelle recherche"""
    keywords: List[str] = Field(..., min_items=1, description="Liste de mots-clés à rechercher")
    price_min: float = Field(..., ge=0, description="Prix minimum")
    price_max: float = Field(..., gt=0, description="Prix maximum")
    currency: str = Field(default="EUR", description="Devise")


class SearchResponse(BaseModel):
    """Schéma de réponse pour une recherche"""
    id: UUID
    keywords: List[str]
    price_min: float
    price_max: float
    currency: str
    status: SearchStatus
    created_at: datetime
    completed_at: Optional[datetime] = None
    result_count: Optional[int] = None

    class Config:
        from_attributes = True


class SearchListResponse(BaseModel):
    """Schéma de réponse pour la liste des recherches"""
    searches: List[SearchResponse]
    total: int
    offset: int
    limit: int
