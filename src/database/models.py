"""Modèles SQLAlchemy pour la base de données"""
import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Float, Boolean, DateTime, Text, 
    ForeignKey, Enum, ARRAY
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import enum

from src.database.connection import Base


class SearchStatus(str, enum.Enum):
    """Statut d'une recherche"""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class Search(Base):
    """Table des recherches de scraping"""
    __tablename__ = "searches"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    keywords = Column(ARRAY(Text), nullable=False)  # Support multi-mots-clés
    price_min = Column(Float, nullable=False)
    price_max = Column(Float, nullable=False)
    currency = Column(String(10), nullable=False, default="EUR")
    status = Column(
        Enum(SearchStatus, native_enum=False), 
        nullable=False, 
        default=SearchStatus.PENDING
    )
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    
    # Relation avec les résultats
    results = relationship("Result", back_populates="search", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Search(id={self.id}, keywords={self.keywords}, status={self.status})>"


class Result(Base):
    """Table des résultats de scraping"""
    __tablename__ = "results"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    search_id = Column(UUID(as_uuid=True), ForeignKey("searches.id"), nullable=False)
    
    # Données du produit
    site = Column(String(100), nullable=False)
    title = Column(Text, nullable=False)
    price = Column(Float, nullable=False)
    currency = Column(String(10), nullable=False, default="EUR")
    url = Column(Text, nullable=False)
    image_url = Column(Text, nullable=True)
    description = Column(Text, nullable=True)
    
    # Validation Ollama
    is_validated = Column(Boolean, nullable=False, default=False)
    validation_reason = Column(Text, nullable=True)
    
    # Gestion utilisateur
    is_favorite = Column(Boolean, nullable=False, default=False)
    is_deleted = Column(Boolean, nullable=False, default=False)
    
    # Métadonnées
    scraped_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    
    # Relation avec la recherche
    search = relationship("Search", back_populates="results")

    def __repr__(self):
        return f"<Result(id={self.id}, title={self.title[:30]}, price={self.price})>"
