import os
import ollama
from src.config.loader import load_config
from src.scraper.graph import create_scraper_graph

def ensure_ollama_model(model_name: str, base_url: str):
    print(f"Checking Ollama model: {model_name} at {base_url}")
    client = ollama.Client(host=base_url)
    try:
        client.show(model_name)
        print(f"Model {model_name} is already available.")
    except ollama.ResponseError:
        print(f"Model {model_name} not found. Pulling it...")
        client.pull(model_name)
        print(f"Model {model_name} pulled successfully.")

def main():
    # 1. Load configuration
    try:
        config = load_config()
    except Exception as e:
        print(f"Failed to load config: {e}")
        return

    # 2. Ensure Ollama is ready
    ollama_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    if config.validation.use_ollama:
        try:
            ensure_ollama_model(config.validation.model, ollama_url)
        except Exception as e:
            print(f"Could not connect to Ollama or pull model: {e}")
            print("Validation will be skipped or might fail.")

    # 3. Create and run graph
    graph = create_scraper_graph()
    
    initial_state = {
        "config": config,
        "raw_results": [],
        "validated_results": [],
        "filtered_results": [],
        "current_site_index": 0
    }
    
    print("Starting scraping process...")
    final_state = graph.invoke(initial_state)
    
    print("\n--- Scraping Summary ---")
    print(f"Total raw items found: {len(final_state.get('raw_results', []))}")
    print(f"Total items validated: {len(final_state.get('validated_results', []))}")
    print(f"Total items filtered (price): {len(final_state.get('filtered_results', []))}")
    print("Results have been saved to results.json")

if __name__ == "__main__":
    main()
