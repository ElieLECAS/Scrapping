"""Script pour migrer les résultats JSON existants vers PostgreSQL"""
import json
import sys
import os
from datetime import datetime

# Ajouter le répertoire parent au path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.database.connection import SessionLocal, init_db
from src.database.repositories.search_repository import SearchRepository
from src.database.repositories.result_repository import ResultRepository
from src.database.models import SearchStatus


def migrate_json_to_db(json_file_path: str = "results.json"):
    """
    Migrer les résultats JSON existants vers la base de données PostgreSQL
    
    Args:
        json_file_path: Chemin vers le fichier JSON à migrer
    """
    print("🚀 Démarrage de la migration JSON vers PostgreSQL...")
    
    # Vérifier que le fichier existe
    if not os.path.exists(json_file_path):
        print(f"❌ Fichier {json_file_path} introuvable")
        return
    
    # Charger les données JSON
    print(f"📖 Lecture du fichier {json_file_path}...")
    with open(json_file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Initialiser la base de données
    print("🗄️  Initialisation de la base de données...")
    init_db()
    
    # Créer une session
    db = SessionLocal()
    
    try:
        search_repo = SearchRepository(db)
        result_repo = ResultRepository(db)
        
        # Extraire les informations de la recherche
        keywords = [data.get("search_query", "Unknown")]
        price_range = data.get("price_range", {})
        price_min = price_range.get("min", 0.0)
        price_max = price_range.get("max", 1000.0)
        currency = price_range.get("currency", "EUR")
        
        # Créer une nouvelle recherche
        print(f"✨ Création de la recherche avec mots-clés: {keywords}")
        search = search_repo.create(
            keywords=keywords,
            price_min=price_min,
            price_max=price_max,
            currency=currency
        )
        
        # Marquer la recherche comme complétée immédiatement
        search_repo.update_status(search.id, SearchStatus.COMPLETED)
        
        print(f"✅ Recherche créée avec ID: {search.id}")
        
        # Migrer les résultats
        results_data = data.get("results", [])
        print(f"📦 Migration de {len(results_data)} résultats...")
        
        migrated_count = 0
        for idx, result in enumerate(results_data, 1):
            try:
                # Extraire le prix numérique
                price_raw = result.get("price_raw", "0")
                try:
                    clean_price = "".join(c for c in price_raw if c.isdigit() or c in ".,")
                    clean_price = clean_price.replace(",", ".")
                    price = float(clean_price)
                except:
                    price = result.get("price", 0.0)
                
                # Créer le résultat
                result_repo.create(
                    search_id=search.id,
                    site=result.get("site", "Unknown"),
                    title=result.get("title", ""),
                    price=price,
                    currency=result.get("currency", currency),
                    url=result.get("url", ""),
                    image_url=result.get("image_url"),
                    description=result.get("description"),
                    is_validated=result.get("validated", False),
                    validation_reason=result.get("validation_reason")
                )
                
                migrated_count += 1
                
                if idx % 10 == 0:
                    print(f"   ⏳ Migré {idx}/{len(results_data)} résultats...")
                    
            except Exception as e:
                print(f"   ⚠️  Erreur lors de la migration du résultat {idx}: {e}")
                continue
        
        print(f"\n{'='*60}")
        print(f"✅ Migration terminée avec succès!")
        print(f"📊 Statistiques:")
        print(f"   - Recherche ID: {search.id}")
        print(f"   - Mots-clés: {', '.join(keywords)}")
        print(f"   - Résultats migrés: {migrated_count}/{len(results_data)}")
        print(f"{'='*60}\n")
        
        return search.id
        
    except Exception as e:
        print(f"❌ Erreur lors de la migration: {e}")
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    # Permettre de spécifier le fichier JSON en argument
    json_file = sys.argv[1] if len(sys.argv) > 1 else "results.json"
    migrate_json_to_db(json_file)
