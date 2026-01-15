"""Repository pour les opérations CRUD sur les recherches"""
from typing import List, Optional
from uuid import UUID
from sqlalchemy.orm import Session
from datetime import datetime

from src.database.models import Search, SearchStatus


class SearchRepository:
    """Gestion des opérations base de données pour les recherches"""
    
    def __init__(self, db: Session):
        self.db = db
    
    def create(self, keywords: List[str], price_min: float, price_max: float, 
               currency: str = "EUR") -> Search:
        """Créer une nouvelle recherche"""
        search = Search(
            keywords=keywords,
            price_min=price_min,
            price_max=price_max,
            currency=currency,
            status=SearchStatus.PENDING
        )
        self.db.add(search)
        self.db.commit()
        self.db.refresh(search)
        return search
    
    def get_by_id(self, search_id: UUID) -> Optional[Search]:
        """Récupérer une recherche par son ID"""
        return self.db.query(Search).filter(Search.id == search_id).first()
    
    def get_all(self, limit: int = 100, offset: int = 0) -> List[Search]:
        """Récupérer toutes les recherches"""
        return self.db.query(Search).order_by(
            Search.created_at.desc()
        ).limit(limit).offset(offset).all()
    
    def update_status(self, search_id: UUID, status: SearchStatus) -> Optional[Search]:
        """Mettre à jour le statut d'une recherche"""
        search = self.get_by_id(search_id)
        if search:
            search.status = status
            if status == SearchStatus.COMPLETED:
                search.completed_at = datetime.utcnow()
            self.db.commit()
            self.db.refresh(search)
        return search
    
    def delete(self, search_id: UUID) -> bool:
        """Supprimer une recherche"""
        search = self.get_by_id(search_id)
        if search:
            self.db.delete(search)
            self.db.commit()
            return True
        return False
