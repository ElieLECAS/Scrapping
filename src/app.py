"""Application FastAPI principale"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from src.database.connection import init_db
from src.api.routes import searches, results
from src.api.routes.websocket import router as websocket_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestion du cycle de vie de l'application"""
    # Startup
    print("🚀 Initialisation de la base de données...")
    init_db()
    print("✅ Base de données initialisée")
    
    yield
    
    # Shutdown
    print("👋 Arrêt de l'application...")


# Créer l'application FastAPI
app = FastAPI(
    title="Scraping API",
    description="API pour le scraping de produits avec validation IA",
    version="2.0.0",
    lifespan=lifespan
)

# Configuration CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # Vite et React
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Enregistrer les routes
app.include_router(searches.router)
app.include_router(results.router)
app.include_router(websocket_router)


@app.get("/")
async def root():
    """Point d'entrée racine"""
    return {
        "name": "Scraping API",
        "version": "2.0.0",
        "status": "running",
        "endpoints": {
            "searches": "/api/searches",
            "results": "/api/results",
            "websocket": "/ws/scraping/{search_id}",
            "docs": "/docs"
        }
    }


@app.get("/health")
async def health_check():
    """Vérification de santé de l'API"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.app:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
