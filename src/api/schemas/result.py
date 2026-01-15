"""Schémas Pydantic pour les résultats"""
from pydantic import BaseModel, Field
from typing import Optional, List
from uuid import UUID
from datetime import datetime


class ResultResponse(BaseModel):
    """Schéma de réponse pour un résultat"""
    id: UUID
    search_id: UUID
    site: str
    title: str
    price: float
    currency: str
    url: str
    image_url: Optional[str] = None
    description: Optional[str] = None
    is_validated: bool
    validation_reason: Optional[str] = None
    is_favorite: bool
    is_deleted: bool
    scraped_at: datetime

    class Config:
        from_attributes = True


class ResultListResponse(BaseModel):
    """Schéma de réponse pour la liste des résultats"""
    results: List[ResultResponse]
    total: int
    offset: int
    limit: int
    available_sites: List[str] = []


class ResultFilters(BaseModel):
    """Filtres pour la recherche de résultats"""
    search_id: Optional[UUID] = None
    only_favorites: bool = False
    exclude_deleted: bool = True
    site_filter: Optional[str] = None
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    search_text: Optional[str] = None
    limit: int = Field(default=1000, le=1000)
    offset: int = Field(default=0, ge=0)


class FavoriteToggleResponse(BaseModel):
    """Réponse pour le toggle de favori"""
    id: UUID
    is_favorite: bool


class DeleteResponse(BaseModel):
    """Réponse pour la suppression logique"""
    id: UUID
    is_deleted: bool
