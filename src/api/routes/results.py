"""Routes API pour les résultats"""
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, Query, Response
from sqlalchemy.orm import Session
import csv
import io

from src.api.dependencies import get_db
from src.api.schemas.result import (
    ResultResponse, ResultListResponse, ResultFilters,
    FavoriteToggleResponse, DeleteResponse
)
from src.database.repositories.result_repository import ResultRepository

router = APIRouter(prefix="/api/results", tags=["results"])


@router.get("", response_model=ResultListResponse)
async def list_results(
    search_id: Optional[UUID] = Query(None),
    only_favorites: bool = Query(False),
    exclude_deleted: bool = Query(True),
    site_filter: Optional[str] = Query(None),
    min_price: Optional[float] = Query(None),
    max_price: Optional[float] = Query(None),
    search_text: Optional[str] = Query(None),
    limit: int = Query(1000, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """Lister les résultats avec filtres optionnels"""
    if not search_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="search_id is required"
        )
    
    result_repo = ResultRepository(db)
    
    results = result_repo.get_by_search(
        search_id=search_id,
        only_favorites=only_favorites,
        exclude_deleted=exclude_deleted,
        site_filter=site_filter,
        min_price=min_price,
        max_price=max_price,
        search_text=search_text,
        limit=limit,
        offset=offset
    )
    
    total = result_repo.count_by_search(search_id, exclude_deleted=exclude_deleted)
    available_sites = result_repo.get_sites_by_search(search_id)
    
    return ResultListResponse(
        results=[ResultResponse.model_validate(r) for r in results],
        total=total,
        offset=offset,
        limit=limit,
        available_sites=available_sites
    )


@router.patch("/{result_id}/favorite", response_model=FavoriteToggleResponse)
async def toggle_favorite(
    result_id: UUID,
    db: Session = Depends(get_db)
):
    """Basculer le statut favori d'un résultat"""
    result_repo = ResultRepository(db)
    
    result = result_repo.toggle_favorite(result_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Result {result_id} not found"
        )
    
    return FavoriteToggleResponse(
        id=result.id,
        is_favorite=result.is_favorite
    )


@router.patch("/{result_id}/delete", response_model=DeleteResponse)
async def soft_delete_result(
    result_id: UUID,
    db: Session = Depends(get_db)
):
    """Supprimer logiquement un résultat"""
    result_repo = ResultRepository(db)
    
    result = result_repo.soft_delete(result_id)
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Result {result_id} not found"
        )
    
    return DeleteResponse(
        id=result.id,
        is_deleted=result.is_deleted
    )


@router.get("/export", response_class=Response)
async def export_results(
    search_id: UUID = Query(...),
    only_favorites: bool = Query(False),
    exclude_deleted: bool = Query(True),
    db: Session = Depends(get_db)
):
    """Exporter les résultats en CSV"""
    result_repo = ResultRepository(db)
    
    results = result_repo.get_by_search(
        search_id=search_id,
        only_favorites=only_favorites,
        exclude_deleted=exclude_deleted,
        limit=10000
    )
    
    # Créer le CSV
    output = io.StringIO()
    writer = csv.writer(output)
    
    # En-têtes
    writer.writerow([
        "ID", "Site", "Titre", "Prix", "Devise", "URL", 
        "URL Image", "Validé", "Favori", "Date"
    ])
    
    # Données
    for result in results:
        writer.writerow([
            str(result.id),
            result.site,
            result.title,
            result.price,
            result.currency,
            result.url,
            result.image_url or "",
            "Oui" if result.is_validated else "Non",
            "Oui" if result.is_favorite else "Non",
            result.scraped_at.isoformat()
        ])
    
    csv_content = output.getvalue()
    output.close()
    
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=results_{search_id}.csv"
        }
    )
