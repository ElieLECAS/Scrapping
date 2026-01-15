"""Service d'orchestration du scraping"""
import asyncio
from uuid import UUID
from typing import List, Dict, Any
import os

from src.database.connection import SessionLocal
from src.database.repositories.search_repository import SearchRepository
from src.database.repositories.result_repository import ResultRepository
from src.database.models import SearchStatus
from src.config.loader import load_config
from src.services.websocket_manager import manager


def run_scraping_task(search_id: UUID):
    """Point d'entrée synchrone pour lancer le scraping en arrière-plan"""
    asyncio.run(scrape_async(search_id))


async def scrape_async(search_id: UUID):
    """Fonction asynchrone principale de scraping"""
    db = SessionLocal()
    
    try:
        search_repo = SearchRepository(db)
        result_repo = ResultRepository(db)
        
        # Récupérer la recherche
        search = search_repo.get_by_id(search_id)
        if not search:
            print(f"❌ Search {search_id} not found")
            return
        
        # Mettre à jour le statut
        search_repo.update_status(search_id, SearchStatus.RUNNING)
        
        # Charger la configuration
        config = load_config()
        
        # Notifier le début
        await manager.send_message(str(search_id), {
            "type": "status",
            "status": "started",
            "message": "Démarrage du scraping..."
        })
        
        # Importer le worker asynchrone
        from src.services.async_workers import scrape_all_keywords
        
        # Lancer le scraping
        all_results = await scrape_all_keywords(
            keywords=search.keywords,
            sites=config.sites,
            price_range=config.search.price_range,
            currency=search.currency,
            validation_config=config.validation,
            search_id=search_id
        )
        
        # Déduplication des résultats par URL
        seen_urls = set()
        deduplicated_results = []
        for result in all_results:
            url = result.get("url", "")
            # Nettoyer l'URL pour la comparaison (enlever les paramètres de tracking)
            clean_url = url.split('?')[0] if url else ""
            if clean_url and clean_url not in seen_urls:
                seen_urls.add(clean_url)
                deduplicated_results.append(result)
            else:
                print(f"🔄 Doublon détecté et ignoré: {result.get('title', '')[:50]}")
        
        print(f"✨ Déduplication: {len(all_results)} résultats → {len(deduplicated_results)} uniques")
        
        # Notifier de la déduplication
        if len(all_results) > len(deduplicated_results):
            duplicates_count = len(all_results) - len(deduplicated_results)
            await manager.send_message(str(search_id), {
                "type": "info",
                "message": f"🔄 {duplicates_count} doublon(s) supprimé(s)"
            })
        
        # Sauvegarder les résultats dans la base
        results_data = []
        for result in deduplicated_results:
            results_data.append({
                "search_id": search_id,
                "site": result["site"],
                "title": result["title"],
                "price": result["price"],
                "currency": result["currency"],
                "url": result["url"],
                "image_url": result.get("image_url"),
                "description": result.get("description"),
                "is_validated": result.get("validated", False),
                "validation_reason": result.get("validation_reason")
            })
        
        if results_data:
            result_repo.bulk_create(results_data)
        
        # Mettre à jour le statut
        search_repo.update_status(search_id, SearchStatus.COMPLETED)
        
        # Notifier la fin
        await manager.send_message(str(search_id), {
            "type": "status",
            "status": "completed",
            "message": f"Scraping terminé ! {len(results_data)} résultats trouvés.",
            "total_results": len(results_data)
        })
        
        print(f"✅ Scraping completed for search {search_id}: {len(results_data)} results")
        
    except Exception as e:
        print(f"❌ Error during scraping: {e}")
        search_repo.update_status(search_id, SearchStatus.FAILED)
        
        await manager.send_message(str(search_id), {
            "type": "status",
            "status": "failed",
            "message": f"Erreur: {str(e)}"
        })
    
    finally:
        db.close()
