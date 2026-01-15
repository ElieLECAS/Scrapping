"""Routes API pour les recherches"""
from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.orm import Session

from src.api.dependencies import get_db
from src.api.schemas.search import SearchCreate, SearchResponse, SearchListResponse
from src.database.repositories.search_repository import SearchRepository
from src.database.repositories.result_repository import ResultRepository
from src.database.models import SearchStatus

router = APIRouter(prefix="/api/searches", tags=["searches"])


@router.post("", response_model=SearchResponse, status_code=status.HTTP_201_CREATED)
async def create_search(
    search_data: SearchCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Créer une nouvelle recherche et lancer le scraping en arrière-plan"""
    search_repo = SearchRepository(db)
    
    # Créer la recherche
    search = search_repo.create(
        keywords=search_data.keywords,
        price_min=search_data.price_min,
        price_max=search_data.price_max,
        currency=search_data.currency
    )
    
    # Importer ici pour éviter les imports circulaires
    from src.services.scraper_service import run_scraping_task
    
    # Lancer le scraping en arrière-plan
    background_tasks.add_task(run_scraping_task, search.id)
    
    response = SearchResponse.model_validate(search)
    response.result_count = 0
    return response


@router.get("", response_model=SearchListResponse)
async def list_searches(
    limit: int = 100,
    offset: int = 0,
    db: Session = Depends(get_db)
):
    """Lister toutes les recherches"""
    search_repo = SearchRepository(db)
    result_repo = ResultRepository(db)
    
    searches = search_repo.get_all(limit=limit, offset=offset)
    
    # Enrichir avec le nombre de résultats
    response_searches = []
    for search in searches:
        search_response = SearchResponse.model_validate(search)
        search_response.result_count = result_repo.count_by_search(search.id)
        response_searches.append(search_response)
    
    return SearchListResponse(
        searches=response_searches,
        total=len(response_searches),
        offset=offset,
        limit=limit
    )


@router.get("/{search_id}", response_model=SearchResponse)
async def get_search(
    search_id: UUID,
    db: Session = Depends(get_db)
):
    """Récupérer les détails d'une recherche"""
    search_repo = SearchRepository(db)
    result_repo = ResultRepository(db)
    
    search = search_repo.get_by_id(search_id)
    if not search:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Search {search_id} not found"
        )
    
    response = SearchResponse.model_validate(search)
    response.result_count = result_repo.count_by_search(search.id)
    return response


@router.delete("/{search_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_search(
    search_id: UUID,
    db: Session = Depends(get_db)
):
    """Supprimer une recherche et tous ses résultats"""
    search_repo = SearchRepository(db)
    
    success = search_repo.delete(search_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Search {search_id} not found"
        )
    
    return None
