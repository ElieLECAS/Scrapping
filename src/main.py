import os
import sys
import ollama
from src.config.loader import load_config
from src.scraper.graph import create_scraper_graph

def log(message: str, level: str = "INFO"):
    """Fonction de logging avec flush pour affichage immédiat"""
    print(f"[{level}] {message}", flush=True)
    sys.stdout.flush()

def ensure_ollama_model(model_name: str, base_url: str):
    log(f"🔍 Vérification du modèle Ollama: {model_name} à {base_url}")
    try:
        client = ollama.Client(host=base_url)
        log(f"✅ Connexion à Ollama réussie")
        try:
            client.show(model_name)
            log(f"✅ Modèle {model_name} déjà disponible")
        except ollama.ResponseError:
            log(f"⚠️  Modèle {model_name} non trouvé. Téléchargement en cours...")
            client.pull(model_name)
            log(f"✅ Modèle {model_name} téléchargé avec succès")
    except Exception as e:
        log(f"❌ Erreur lors de la connexion à Ollama: {e}", "ERROR")
        raise

def main():
    log("=" * 60)
    log("🚀 DÉMARRAGE DU SCRAPER DE MARCHÉS PUBLICS")
    log("=" * 60)
    
    # 1. Load configuration
    log("\n📋 ÉTAPE 1: Chargement de la configuration...")
    try:
        config = load_config()
        log(f"✅ Configuration chargée avec succès")
        log(f"   - {len(config.sites)} sites configurés")
        log(f"   - {len(config.search.keywords)} mots-clés")
        log(f"   - {len(config.search.location.regions)} régions ciblées")
    except Exception as e:
        log(f"❌ Échec du chargement de la configuration: {e}", "ERROR")
        return

    # 2. Ensure Ollama is ready
    log("\n🤖 ÉTAPE 2: Vérification d'Ollama...")
    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    log(f"   URL Ollama: {ollama_url}")
    
    if config.validation.use_ollama:
        try:
            ensure_ollama_model(config.validation.model, ollama_url)
            log(f"✅ Ollama est prêt pour la validation")
        except Exception as e:
            log(f"⚠️  Impossible de se connecter à Ollama ou de télécharger le modèle: {e}", "WARNING")
            log("   La validation sera ignorée ou pourrait échouer", "WARNING")
    else:
        log("ℹ️  Validation Ollama désactivée dans la configuration")

    # 3. Create and run graph
    log("\n🕸️  ÉTAPE 3: Création du graphe de workflow...")
    try:
        graph = create_scraper_graph()
        log("✅ Graphe créé avec succès")
    except Exception as e:
        log(f"❌ Erreur lors de la création du graphe: {e}", "ERROR")
        return
    
    initial_state = {
        "config": config,
        "raw_results": [],
        "validated_results": [],
        "filtered_results": [],
        "current_site_index": 0,
        "current_keyword_index": 0
    }
    
    log("\n🔍 ÉTAPE 4: Démarrage du processus de scraping...")
    log(f"   Mots-clés: {', '.join(config.search.keywords)}")
    log(f"   Régions ciblées: {', '.join(config.search.location.regions)}")
    log(f"   Départements ciblés: {', '.join(config.search.location.departments)}")
    log(f"   Total de combinaisons à traiter: {len(config.sites) * len(config.search.keywords)}")
    
    try:
        log("\n▶️  Exécution du workflow...")
        final_state = graph.invoke(initial_state)
        log("✅ Workflow terminé")
    except Exception as e:
        log(f"❌ Erreur lors de l'exécution du workflow: {e}", "ERROR")
        import traceback
        log(traceback.format_exc(), "ERROR")
        return
    
    log("\n" + "=" * 60)
    log("📊 RÉSUMÉ DU SCRAPING")
    log("=" * 60)
    log(f"   Total d'items bruts trouvés: {len(final_state.get('raw_results', []))}")
    log(f"   Total d'items validés: {len(final_state.get('validated_results', []))}")
    log(f"   Total d'items filtrés (localisation): {len(final_state.get('filtered_results', []))}")
    log("✅ Résultats sauvegardés dans results.json")
    log("=" * 60)

if __name__ == "__main__":
    main()
