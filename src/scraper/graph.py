from langgraph.graph import StateGraph, END
from src.scraper.nodes import (
    ScraperState, 
    scrape_node, 
    validate_mission_node, 
    filter_location_node, 
    export_json_node
)

def should_continue_scraping(state: ScraperState):
    """Détermine si on doit continuer le scraping ou passer à la validation"""
    import sys
    config = state["config"]
    site_index = state.get("current_site_index", 0)
    keyword_index = state.get("current_keyword_index", 0)
    
    print(f"[GRAPH] Décision de routage - Site: {site_index}/{len(config.sites)}, Keyword: {keyword_index}/{len(config.search.keywords)}", flush=True)
    
    # Si on a terminé tous les sites, passer à la validation
    if site_index >= len(config.sites):
        print(f"[GRAPH] ✅ Tous les sites traités -> Passage à la validation", flush=True)
        sys.stdout.flush()
        return "validate"
    
    # Si on a terminé tous les mots-clés pour le site actuel, passer au site suivant
    if keyword_index >= len(config.search.keywords):
        print(f"[GRAPH] ✅ Tous les mots-clés traités pour ce site -> Passage au site suivant", flush=True)
        sys.stdout.flush()
        return "scrape"  # Retourner au scraping pour le site suivant
    
    # Sinon, continuer le scraping
    print(f"[GRAPH] ➡️  Continuation du scraping", flush=True)
    sys.stdout.flush()
    return "scrape"

def create_scraper_graph():
    workflow = StateGraph(ScraperState)

    # Add nodes
    workflow.add_node("scrape", scrape_node)
    workflow.add_node("validate", validate_mission_node)
    workflow.add_node("filter_location", filter_location_node)
    workflow.add_node("export", export_json_node)

    # Set entry point
    workflow.set_entry_point("scrape")

    # Add edges
    workflow.add_conditional_edges(
        "scrape",
        should_continue_scraping,
        {
            "scrape": "scrape",
            "validate": "validate"
        }
    )
    
    workflow.add_edge("validate", "filter_location")
    workflow.add_edge("filter_location", "export")
    workflow.add_edge("export", END)

    return workflow.compile()
