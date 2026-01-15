"""Workers asynchrones pour le scraping parallèle"""
import asyncio
from typing import List, Dict, Any
from uuid import UUID
import time
import random

from src.config.loader import SiteConfig, PriceRange, ValidationConfig
from src.scraper.async_scraper import scrape_site_async
from src.services.websocket_manager import manager


async def scrape_all_keywords(
    keywords: List[str],
    sites: List[SiteConfig],
    price_range: PriceRange,
    currency: str,
    validation_config: ValidationConfig,
    search_id: UUID,
    max_concurrent_workers: int = 3
) -> List[Dict[str, Any]]:
    """
    Scraper tous les mots-clés sur tous les sites de manière asynchrone
    
    Args:
        keywords: Liste de mots-clés à rechercher
        sites: Liste des sites à scraper
        price_range: Fourchette de prix
        currency: Devise
        validation_config: Configuration de validation Ollama
        search_id: ID de la recherche pour le WebSocket
        max_concurrent_workers: Nombre maximum de scrapers en parallèle
    
    Returns:
        Liste de tous les résultats trouvés
    """
    all_results = []
    semaphore = asyncio.Semaphore(max_concurrent_workers)
    
    # Créer toutes les tâches de scraping
    tasks = []
    total_tasks = len(keywords) * len(sites)
    task_counter = {"completed": 0}
    
    for keyword in keywords:
        for site in sites:
            task = scrape_with_semaphore(
                semaphore=semaphore,
                site=site,
                keyword=keyword,
                price_range=price_range,
                currency=currency,
                validation_config=validation_config,
                search_id=search_id,
                task_counter=task_counter,
                total_tasks=total_tasks
            )
            tasks.append(task)
    
    # Exécuter toutes les tâches en parallèle (limité par le semaphore)
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Collecter tous les résultats
    for result in results:
        if isinstance(result, list):
            all_results.extend(result)
        elif isinstance(result, Exception):
            print(f"❌ Task failed with error: {result}")
    
    return all_results


async def scrape_with_semaphore(
    semaphore: asyncio.Semaphore,
    site: SiteConfig,
    keyword: str,
    price_range: PriceRange,
    currency: str,
    validation_config: ValidationConfig,
    search_id: UUID,
    task_counter: Dict[str, int],
    total_tasks: int
) -> List[Dict[str, Any]]:
    """
    Wrapper pour scraper avec limitation de concurrence
    """
    async with semaphore:
        # Notifier le début
        await manager.send_message(str(search_id), {
            "type": "progress",
            "keyword": keyword,
            "site": site.name,
            "status": "started",
            "progress": task_counter["completed"] / total_tasks
        })
        
        try:
            # Scraper le site
            results = await scrape_site_async(
                site=site,
                keyword=keyword,
                price_range=price_range,
                currency=currency,
                validation_config=validation_config
            )
            
            # Incrémenter le compteur
            task_counter["completed"] += 1
            
            # Notifier le succès
            await manager.send_message(str(search_id), {
                "type": "progress",
                "keyword": keyword,
                "site": site.name,
                "status": "completed",
                "found": len(results),
                "progress": task_counter["completed"] / total_tasks
            })
            
            return results
            
        except Exception as e:
            print(f"❌ Error scraping {site.name} for '{keyword}': {e}")
            task_counter["completed"] += 1
            
            # Notifier l'erreur
            await manager.send_message(str(search_id), {
                "type": "progress",
                "keyword": keyword,
                "site": site.name,
                "status": "failed",
                "error": str(e),
                "progress": task_counter["completed"] / total_tasks
            })
            
            return []
