import json
import os
import time
import random
from typing import List, Dict, Any, TypedDict
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from bs4 import BeautifulSoup
from fake_useragent import UserAgent
from langchain_ollama import OllamaLLM
from src.config.loader import AppConfig

class ScraperState(TypedDict):
    config: AppConfig
    raw_results: List[Dict[str, Any]]
    validated_results: List[Dict[str, Any]]
    filtered_results: List[Dict[str, Any]]
    current_site_index: int

def get_selenium_driver():
    """Configure et retourne un driver Selenium avec Chrome headless et User-Agent aléatoire"""
    # Rotation des User-Agents pour éviter la détection
    ua = UserAgent()
    user_agent = ua.random
    
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument(f"user-agent={user_agent}")
    chrome_options.add_argument("--lang=fr-FR")
    
    print(f"🔀 Using User-Agent: {user_agent[:60]}...")
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    return driver

def scrape_node(state: ScraperState) -> Dict[str, Any]:
    config = state["config"]
    site_index = state.get("current_site_index", 0)
    
    if site_index >= len(config.sites):
        return {"raw_results": state.get("raw_results", [])}

    site = config.sites[site_index]
    query = config.search.query
    search_url = f"{site.search_url}{query.replace(' ', '+')}"
    
    print(f"\n{'='*60}")
    print(f"🔍 Scraping {site.name}: {search_url}")
    print(f"{'='*60}\n")
    
    # Délai aléatoire avant de commencer le scraping (5-15 secondes)
    delay = random.uniform(5, 15)
    print(f"⏳ Waiting {delay:.1f} seconds before scraping {site.name}...")
    time.sleep(delay)
    
    new_results = []
    driver = None
    
    try:
        driver = get_selenium_driver()
        driver.get(search_url)
        
        # Attendre que la page charge complètement
        time.sleep(8)  # Attente plus longue pour le JS
        
        print(f"✅ Page loaded for {site.name}")
        
        if "vinted" in site.url.lower():
            # Attendre les éléments de grille avec un timeout plus long
            try:
                WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.TAG_NAME, "article"))
                )
                print("✅ Articles detected on Vinted")
            except Exception as e:
                print(f"⚠️  Timeout waiting for Vinted articles: {e}")
            
            # Scroll progressif pour charger plus d'éléments
            for i in range(3):
                driver.execute_script(f"window.scrollTo(0, {1000 * (i + 1)});")
                time.sleep(1.5)
            
            # Chercher les articles (Vinted utilise des balises <article>)
            items_selenium = driver.find_elements(By.TAG_NAME, "article")
            print(f"📦 Found {len(items_selenium)} article elements on Vinted")
            
            for idx, item_sel in enumerate(items_selenium[:30]):  # Limiter à 30 résultats
                # Délai aléatoire entre chaque item (5-15 secondes)
                if idx > 0:  # Pas de délai pour le premier item
                    delay = random.uniform(5, 15)
                    print(f"⏳ Waiting {delay:.1f} seconds before processing next item...")
                    time.sleep(delay)
                
                try:
                    # Debug: afficher tout le texte de l'article
                    full_text = item_sel.text
                    print(f"\n--- Item {idx+1} full text preview ---")
                    print(full_text[:200] if full_text else "NO TEXT")
                    
                    # Stratégie multi-sélecteurs pour le titre
                    title = ""
                    try:
                        # Fallback intelligent: extraire du texte complet
                        # Le titre est généralement la 2ème ou 3ème ligne (après le numéro)
                        lines = full_text.split('\n')
                        
                        # Chercher une ligne qui ressemble à un titre de produit
                        for line in lines:
                            clean_line = line.strip()
                            # Un titre valide : > 10 caractères, pas de €, pas juste des chiffres
                            if (len(clean_line) > 10 and 
                                '€' not in clean_line and 
                                not clean_line.replace(' ', '').replace(',', '').isdigit() and
                                'Taille' not in clean_line and
                                'état' not in clean_line and
                                'incl' not in clean_line):
                                title = clean_line
                                print(f"✅ Title extracted: {title[:60]}...")
                                break
                        
                        # Si toujours pas de titre, prendre la 2ème ligne (après le numéro)
                        if not title and len(lines) >= 2:
                            title = lines[1].strip()
                            print(f"⚠️  Using line 2 as title: {title[:60]}...")
                            
                    except Exception as e:
                        print(f"❌ Error finding title: {e}")
                    
                    # Récupérer le prix
                    price = ""
                    try:
                        # Chercher n'importe quel élément contenant €
                        price_elems = item_sel.find_elements(By.XPATH, ".//*[contains(text(), '€')]")
                        for elem in price_elems:
                            text = elem.text.strip()
                            if '€' in text and len(text) < 20:  # Prix valide
                                price = text
                                print(f"💰 Price found: {price}")
                                break
                    except Exception as e:
                        print(f"❌ Error finding price: {e}")
                    
                    # Récupérer le lien
                    url = site.url
                    try:
                        # L'article lui-même ou son parent est souvent un lien
                        link_elem = item_sel.find_element(By.XPATH, ".//ancestor::a[1] | .//a[1]")
                        href = link_elem.get_attribute('href')
                        if href:
                            if href.startswith('/'):
                                url = f"https://www.vinted.fr{href}"
                            else:
                                url = href
                            print(f"🔗 URL: {url[:80]}...")
                    except Exception as e:
                        print(f"⚠️  Could not find URL: {e}")
                    
                    # Récupérer l'image
                    image_url = ""
                    try:
                        img_elem = item_sel.find_element(By.TAG_NAME, "img")
                        image_url = img_elem.get_attribute('src') or img_elem.get_attribute('data-src') or ""
                        if image_url:
                            print(f"🖼️  Image: {image_url[:60]}...")
                    except:
                        pass
                    
                    # Valider et ajouter
                    if title and price and len(title) > 5:
                        new_results.append({
                            "site": site.name,
                            "title": title,
                            "price_raw": price,
                            "url": url,
                            "image_url": image_url,
                            "description": full_text[:300] if full_text else ""
                        })
                        print(f"✅ ✨ Product added: {title[:50]}")
                    else:
                        print(f"⚠️  Skipped (missing data): title={bool(title)}, price={bool(price)}")
                        
                except Exception as e:
                    print(f"❌ Error parsing Vinted item {idx+1}: {e}")
                    continue
        
        elif "ebay" in site.url.lower():
            # Attendre plus longtemps et essayer plusieurs sélecteurs
            print("⏳ Waiting for eBay page to load completely...")
            time.sleep(5)  # Attente supplémentaire
            
            # Scroll progressif pour charger plus d'items
            for i in range(3):
                driver.execute_script(f"window.scrollTo(0, {1000 * (i + 1)});")
                time.sleep(1.5)
            
            # Essayer plusieurs sélecteurs eBay
            items_selenium = []
            selectors = [
                ".s-item",
                "li.s-item",
                "[class*='s-item']",
                "div[class*='srp-river-results'] li",
                "ul.srp-results li"
            ]
            
            for selector in selectors:
                try:
                    items_selenium = driver.find_elements(By.CSS_SELECTOR, selector)
                    if len(items_selenium) > 0:
                        print(f"✅ Found {len(items_selenium)} items with selector: {selector}")
                        break
                except:
                    continue
            
            if len(items_selenium) == 0:
                print("⚠️  No items found with any selector, trying XPath...")
                try:
                    items_selenium = driver.find_elements(By.XPATH, "//li[contains(@class, 's-item')]")
                    print(f"✅ Found {len(items_selenium)} items with XPath")
                except:
                    print("❌ XPath also failed")
            
            print(f"📦 Total items found on eBay: {len(items_selenium)}")
            
            for idx, item_sel in enumerate(items_selenium[:30]):  # Limiter à 30 résultats
                # Délai aléatoire entre chaque item (5-15 secondes)
                if idx > 0:  # Pas de délai pour le premier item
                    delay = random.uniform(5, 15)
                    print(f"⏳ Waiting {delay:.1f} seconds before processing next item...")
                    time.sleep(delay)
                
                try:
                    # Debug - récupérer le texte complet
                    full_text = item_sel.text
                    print(f"\n--- eBay Item {idx+1} preview ---")
                    print(full_text[:200] if full_text else "NO TEXT")
                    
                    # Extraire le titre du texte complet (même logique que Vinted)
                    title = ""
                    lines = full_text.split('\n')
                    
                    # Le titre est généralement la première ligne substantielle
                    for line in lines:
                        clean_line = line.strip()
                        if (len(clean_line) > 15 and 
                            'EUR' not in clean_line and 
                            'Achat' not in clean_line and
                            'Occasion' not in clean_line and
                            'Neuf' not in clean_line and
                            'Particulier' not in clean_line and
                            'fenêtre' not in clean_line):
                            title = clean_line
                            print(f"✅ Title extracted: {title[:60]}...")
                            break
                    
                    # Ignorer les placeholders
                    if not title or "Shop on eBay" in title or len(title) < 10:
                        print(f"⚠️  Skipped (invalid title)")
                        continue
                    
                    # Prix - chercher EUR dans le texte
                    price = ""
                    for line in lines:
                        if 'EUR' in line or '€' in line:
                            # Nettoyer et extraire le prix
                            clean_price = line.strip()
                            if len(clean_price) < 30:  # Pas une longue phrase
                                price = clean_price
                                print(f"💰 Price found: {price}")
                                break
                    
                    if not price:
                        print(f"⚠️  No price found, skipping")
                        continue
                    
                    # Lien
                    url = site.url
                    try:
                        link_elem = item_sel.find_element(By.CSS_SELECTOR, "a")
                        url = link_elem.get_attribute('href') or site.url
                        print(f"🔗 URL: {url[:80]}...")
                    except:
                        pass
                    
                    # Image
                    image_url = ""
                    try:
                        img_elem = item_sel.find_element(By.TAG_NAME, "img")
                        image_url = img_elem.get_attribute('src') or ""
                        if image_url:
                            print(f"🖼️  Image: {image_url[:60]}...")
                    except:
                        pass
                    
                    if title and price:
                        new_results.append({
                            "site": site.name,
                            "title": title,
                            "price_raw": price,
                            "url": url,
                            "image_url": image_url,
                            "description": full_text[:300] if full_text else ""
                        })
                        print(f"✅ ✨ Product added: {title[:50]}")
                        
                except Exception as e:
                    print(f"❌ Error parsing eBay item {idx+1}: {e}")
                    continue
                    
    except Exception as e:
        print(f"❌ Fatal error scraping {site.name}: {e}")
    finally:
        if driver:
            driver.quit()
    
    print(f"\n{'='*60}")
    print(f"📊 Scraped {len(new_results)} products from {site.name}")
    print(f"{'='*60}\n")
    
    current_raw = state.get("raw_results", [])
    return {
        "raw_results": current_raw + new_results,
        "current_site_index": site_index + 1
    }

def validate_playmates_node(state: ScraperState) -> Dict[str, Any]:
    config = state["config"]
    raw_results = state.get("raw_results", [])
    validated = []
    
    if not config.validation.use_ollama:
        # Si pas de validation, garder tout
        for item in raw_results:
            item["validated"] = True
            item["validation_reason"] = "Validation disabled"
        return {"validated_results": raw_results}
    
    llm = OllamaLLM(
        model=config.validation.model,
        base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    )
    
    print(f"\n{'='*60}")
    print(f"🤖 Validating {len(raw_results)} results with Ollama ({config.validation.model})...")
    print(f"{'='*60}\n")
    
    for idx, item in enumerate(raw_results, 1):
        prompt = f"{config.validation.prompt}\n\nArticle: {item['title']}\nDescription: {item.get('description', '')[:200]}\n\nRéponse (OUI/NON + explication):"
        try:
            response = llm.invoke(prompt)
            is_valid = response.strip().upper().startswith("OUI")
            
            item["validated"] = is_valid
            item["validation_reason"] = response.strip()
            
            if is_valid:
                validated.append(item)
                print(f"✅ [{idx}/{len(raw_results)}] ACCEPTED: {item['title'][:50]}")
                print(f"   Reason: {response.strip()[:100]}")
            else:
                print(f"❌ [{idx}/{len(raw_results)}] REJECTED: {item['title'][:50]}")
                print(f"   Reason: {response.strip()[:100]}")
        except Exception as e:
            print(f"⚠️  [{idx}/{len(raw_results)}] Error validating: {e}")
            # En cas d'erreur, on garde quand même
            item["validated"] = True
            item["validation_reason"] = f"Validation error: {str(e)}"
            validated.append(item)
    
    print(f"\n{'='*60}")
    print(f"✅ Validation complete: {len(validated)}/{len(raw_results)} accepted")
    print(f"{'='*60}\n")
            
    return {"validated_results": validated}

def filter_price_node(state: ScraperState) -> Dict[str, Any]:
    config = state["config"]
    validated_results = state.get("validated_results", [])
    filtered = []
    
    min_p = config.search.price_range.min
    max_p = config.search.price_range.max
    
    print(f"\n{'='*60}")
    print(f"💰 Filtering prices: {min_p}€ - {max_p}€")
    print(f"{'='*60}\n")
    
    for idx, item in enumerate(validated_results, 1):
        price_str = item["price_raw"]
        try:
            # Extraction du prix numérique
            clean_price = "".join(c for c in price_str if c.isdigit() or c in ".,")
            clean_price = clean_price.replace(",", ".")
            price_val = float(clean_price)
            
            item["price"] = price_val
            item["currency"] = config.search.currency
            
            if min_p <= price_val <= max_p:
                filtered.append(item)
                print(f"✅ [{idx}] IN RANGE: {item['title'][:40]} - {price_val}€")
            else:
                print(f"❌ [{idx}] OUT OF RANGE: {item['title'][:40]} - {price_val}€")
        except Exception as e:
            print(f"⚠️  [{idx}] Error parsing price '{price_str}': {e}")
    
    print(f"\n{'='*60}")
    print(f"✅ Price filtering complete: {len(filtered)}/{len(validated_results)} in range")
    print(f"{'='*60}\n")
            
    return {"filtered_results": filtered}

def export_json_node(state: ScraperState) -> Dict[str, Any]:
    filtered_results = state.get("filtered_results", [])
    config = state["config"]
    
    # Créer une liste des URLs de recherche
    search_urls = {site.name: f"{site.search_url}{config.search.query.replace(' ', '+')}" for site in config.sites}
    
    output = {
        "search_query": config.search.query,
        "search_urls": search_urls,
        "price_range": {
            "min": config.search.price_range.min,
            "max": config.search.price_range.max,
            "currency": config.search.currency
        },
        "total_count": len(filtered_results),
        "results": filtered_results
    }
    
    with open("results.json", "w", encoding="utf-8") as f:
        json.dump(output, f, indent=4, ensure_ascii=False)
    
    print(f"\n{'='*60}")
    print(f"💾 Exported {len(filtered_results)} results to results.json")
    print(f"{'='*60}\n")
        
    return {"filtered_results": filtered_results}
