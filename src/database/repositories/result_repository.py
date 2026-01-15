"""Repository pour les opérations CRUD sur les résultats"""
from typing import List, Optional, Dict, Any
from uuid import UUID
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_

from src.database.models import Result


class ResultRepository:
    """Gestion des opérations base de données pour les résultats"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create(self, search_id: UUID, site: str, title: str, price: float,
               url: str, currency: str = "EUR", image_url: Optional[str] = None,
               description: Optional[str] = None, is_validated: bool = False,
               validation_reason: Optional[str] = None) -> Result:
        """Créer un nouveau résultat"""
        result = Result(
            search_id=search_id,
            site=site,
            title=title,
            price=price,
            currency=currency,
            url=url,
            image_url=image_url,
            description=description,
            is_validated=is_validated,
            validation_reason=validation_reason
        )
        self.db.add(result)
        self.db.commit()
        self.db.refresh(result)
        return result
    
    def bulk_create(self, results_data: List[Dict[str, Any]]) -> List[Result]:
        """Créer plusieurs résultats en une seule transaction"""
        results = [Result(**data) for data in results_data]
        self.db.bulk_save_objects(results, return_defaults=True)
        self.db.commit()
        return results
    
    def get_by_id(self, result_id: UUID) -> Optional[Result]:
        """Récupérer un résultat par son ID"""
        return self.db.query(Result).filter(Result.id == result_id).first()
    
    def get_by_search(self, search_id: UUID, 
                      only_favorites: bool = False,
                      exclude_deleted: bool = True,
                      site_filter: Optional[str] = None,
                      min_price: Optional[float] = None,
                      max_price: Optional[float] = None,
                      search_text: Optional[str] = None,
                      limit: int = 1000,
                      offset: int = 0) -> List[Result]:
        """Récupérer les résultats d'une recherche avec filtres"""
        query = self.db.query(Result).filter(Result.search_id == search_id)
        
        if exclude_deleted:
            query = query.filter(Result.is_deleted == False)
        
        if only_favorites:
            query = query.filter(Result.is_favorite == True)
        
        if site_filter:
            query = query.filter(Result.site == site_filter)
        
        if min_price is not None:
            query = query.filter(Result.price >= min_price)
        
        if max_price is not None:
            query = query.filter(Result.price <= max_price)
        
        if search_text:
            search_pattern = f"%{search_text}%"
            query = query.filter(
                or_(
                    Result.title.ilike(search_pattern),
                    Result.description.ilike(search_pattern)
                )
            )
        
        return query.order_by(Result.scraped_at.desc()).limit(limit).offset(offset).all()
    
    def count_by_search(self, search_id: UUID, exclude_deleted: bool = True) -> int:
        """Compter les résultats d'une recherche"""
        query = self.db.query(Result).filter(Result.search_id == search_id)
        if exclude_deleted:
            query = query.filter(Result.is_deleted == False)
        return query.count()
    
    def toggle_favorite(self, result_id: UUID) -> Optional[Result]:
        """Basculer le statut favori d'un résultat"""
        result = self.get_by_id(result_id)
        if result:
            result.is_favorite = not result.is_favorite
            self.db.commit()
            self.db.refresh(result)
        return result
    
    def soft_delete(self, result_id: UUID) -> Optional[Result]:
        """Supprimer logiquement un résultat"""
        result = self.get_by_id(result_id)
        if result:
            result.is_deleted = True
            self.db.commit()
            self.db.refresh(result)
        return result
    
    def get_sites_by_search(self, search_id: UUID) -> List[str]:
        """Récupérer la liste des sites ayant des résultats pour une recherche"""
        return [r[0] for r in self.db.query(Result.site).filter(
            Result.search_id == search_id,
            Result.is_deleted == False
        ).distinct().all()]
