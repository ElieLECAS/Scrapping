"""Dépendances FastAPI réutilisables"""
from typing import Generator
from sqlalchemy.orm import Session
from src.database.connection import SessionLocal


def get_db() -> Generator[Session, None, None]:
    """Dependency pour obtenir une session de base de données"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
