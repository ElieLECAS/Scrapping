from langgraph.graph import StateGraph, END
from src.scraper.nodes import (
    ScraperState, 
    scrape_node, 
    validate_playmates_node, 
    filter_price_node, 
    export_json_node
)

def should_continue_scraping(state: ScraperState):
    if state["current_site_index"] < len(state["config"].sites):
        return "scrape"
    return "validate"

def create_scraper_graph():
    workflow = StateGraph(ScraperState)

    # Add nodes
    workflow.add_node("scrape", scrape_node)
    workflow.add_node("validate", validate_playmates_node)
    workflow.add_node("filter", filter_price_node)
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
    
    workflow.add_edge("validate", "filter")
    workflow.add_edge("filter", "export")
    workflow.add_edge("export", END)

    return workflow.compile()
