import json
import os
import time
import random
import re
from typing import List, Dict, Any, TypedDict, Optional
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
    current_keyword_index: int

def get_selenium_driver():
    """Configure et retourne un driver Selenium avec Chrome headless et User-Agent aléatoire"""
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

def extract_location_from_text(text: str, config: AppConfig) -> Dict[str, Optional[str]]:
    """Extrait la région et le département depuis un texte"""
    location_info = {
        "localisation": None,
        "region": None,
        "departement": None
    }
    
    if not text:
        return location_info
    
    text_lower = text.lower()
    
    # Chercher les départements
    for dept in config.search.location.departments:
        if dept in text or f"({dept})" in text:
            location_info["departement"] = dept
            break
    
    # Chercher les régions
    for region in config.search.location.regions:
        if region.lower() in text_lower:
            location_info["region"] = region
            break
    
    # Extraire une localisation complète si possible
    # Chercher des patterns comme "Lille (59)", "Paris (75)", etc.
    location_pattern = r"([A-Za-zÀ-ÿ\s-]+)\s*\(?\s*([0-9]{2,3})\s*\)?"
    matches = re.findall(location_pattern, text)
    if matches:
        location_info["localisation"] = matches[0][0].strip()
        if not location_info["departement"]:
            location_info["departement"] = matches[0][1]
    
    return location_info

def scrape_public_market_item(item_element, site, keyword: str, driver, config: AppConfig) -> Optional[Dict[str, Any]]:
    """Extrait les informations d'un avis de marché public"""
    try:
        full_text = item_element.text
        html_content = item_element.get_attribute('outerHTML')
        
        # Extraire le titre
        title = ""
        try:
            title_elem = item_element.find_element(By.CSS_SELECTOR, "h1, h2, h3, h4, .title, .titre, [class*='title'], [class*='titre']")
            title = title_elem.text.strip()
        except:
            # Fallback: prendre la première ligne substantielle
            lines = full_text.split('\n')
            for line in lines[:5]:
                clean_line = line.strip()
                if len(clean_line) > 20 and len(clean_line) < 200:
                    title = clean_line
                    break
        
        if not title or len(title) < 10:
            return None
        
        # Extraire la description
        description = full_text[:500] if full_text else ""
        
        # Extraire l'URL
        url = site.url
        try:
            link_elem = item_element.find_element(By.CSS_SELECTOR, "a")
            href = link_elem.get_attribute('href')
            if href:
                if href.startswith('/'):
                    url = f"{site.url.rstrip('/')}{href}"
                elif href.startswith('http'):
                    url = href
        except:
            pass
        
        # Extraire les dates (publication, limite)
        date_publication = None
        date_limite = None
        date_patterns = [
            r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
            r"(\d{4}[/-]\d{1,2}[/-]\d{1,2})",
            r"(\d{1,2}\s+\w+\s+\d{4})"
        ]
        dates_found = []
        for pattern in date_patterns:
            dates_found.extend(re.findall(pattern, full_text))
        
        if dates_found:
            date_publication = dates_found[0] if len(dates_found) > 0 else None
            date_limite = dates_found[1] if len(dates_found) > 1 else None
        
        # Extraire le montant estimé
        montant_estime = None
        montant_patterns = [
            r"(\d{1,3}(?:\s?\d{3})*(?:[,.]?\d{2})?)\s*€",
            r"(\d{1,3}(?:\s?\d{3})*(?:[,.]?\d{2})?)\s*EUR",
            r"montant[:\s]+(\d{1,3}(?:\s?\d{3})*(?:[,.]?\d{2})?)",
        ]
        for pattern in montant_patterns:
            match = re.search(pattern, full_text, re.IGNORECASE)
            if match:
                montant_str = match.group(1).replace(' ', '').replace(',', '.')
                try:
                    montant_estime = float(montant_str)
                    break
                except:
                    pass
        
        # Extraire la localisation
        location_info = extract_location_from_text(full_text, config)
        
        return {
            "site": site.name,
            "keyword": keyword,
            "title": title,
            "description": description,
            "date_publication": date_publication,
            "date_limite": date_limite,
            "montant_estime": montant_estime,
            "localisation": location_info["localisation"],
            "region": location_info["region"],
            "departement": location_info["departement"],
            "url": url
        }
    except Exception as e:
        print(f"❌ Error extracting item: {e}")
        return None

def scrape_node(state: ScraperState) -> Dict[str, Any]:
    import sys
    config = state["config"]
    site_index = state.get("current_site_index", 0)
    keyword_index = state.get("current_keyword_index", 0)
    
    print(f"\n[SCRAPE_NODE] Début - Site index: {site_index}/{len(config.sites)}, Keyword index: {keyword_index}/{len(config.search.keywords)}", flush=True)
    sys.stdout.flush()
    
    # Vérifier si on a terminé tous les sites
    if site_index >= len(config.sites):
        print(f"[SCRAPE_NODE] ✅ Tous les sites ont été traités", flush=True)
        return {"raw_results": state.get("raw_results", [])}
    
    # Vérifier si on a terminé tous les mots-clés pour ce site
    if keyword_index >= len(config.search.keywords):
        print(f"[SCRAPE_NODE] ✅ Tous les mots-clés traités pour le site {site_index}. Passage au site suivant.", flush=True)
        return {
            "raw_results": state.get("raw_results", []),
            "current_site_index": site_index + 1,
            "current_keyword_index": 0
        }
    
    site = config.sites[site_index]
    keyword = config.search.keywords[keyword_index]
    
    print(f"[SCRAPE_NODE] Traitement: Site '{site.name}' ({site_index+1}/{len(config.sites)}) - Mot-clé '{keyword}' ({keyword_index+1}/{len(config.search.keywords)})", flush=True)
    
    # Construire l'URL de recherche avec le mot-clé et la géolocalisation
    # Pour certains sites, on peut ajouter des filtres géographiques
    search_query = keyword
    if site.name in ["PLACE", "BOAMP"]:
        # Ajouter les départements dans la recherche
        dept_filter = " OR ".join([f"({dept})" for dept in config.search.location.departments[:3]])
        search_query = f"{keyword} {dept_filter}"
    
    search_url = f"{site.search_url}{search_query.replace(' ', '+')}"
    
    print(f"\n{'='*60}", flush=True)
    print(f"🔍 Scraping {site.name} - Mot-clé: '{keyword}'", flush=True)
    print(f"📍 URL: {search_url[:100]}...", flush=True)
    print(f"{'='*60}\n", flush=True)
    sys.stdout.flush()
    
    # Délai aléatoire avant de commencer le scraping
    delay = random.uniform(5, 15)
    print(f"⏳ Waiting {delay:.1f} seconds before scraping...")
    time.sleep(delay)
    
    new_results = []
    driver = None
    
    try:
        driver = get_selenium_driver()
        driver.get(search_url)
        
        # Attendre que la page charge
        time.sleep(8)
        
        print(f"✅ Page loaded for {site.name}")
        
        # Scroll progressif pour charger plus d'éléments
        for i in range(3):
            driver.execute_script(f"window.scrollTo(0, {1000 * (i + 1)});")
            time.sleep(1.5)
        
        # Sélecteurs génériques pour les avis de marchés publics
        # Chaque site peut avoir des sélecteurs différents
        items_selenium = []
        
        # Essayer plusieurs sélecteurs communs
        selectors = [
            "article",
            ".avis",
            ".market-item",
            ".result-item",
            ".search-result",
            "[class*='avis']",
            "[class*='market']",
            "[class*='result']",
            "li[class*='item']",
            "div[class*='item']"
        ]
        
        for selector in selectors:
            try:
                items_selenium = driver.find_elements(By.CSS_SELECTOR, selector)
                if len(items_selenium) > 0:
                    print(f"✅ Found {len(items_selenium)} items with selector: {selector}")
                    break
            except:
                continue
        
        # Si aucun sélecteur ne fonctionne, utiliser BeautifulSoup sur le HTML
        if len(items_selenium) == 0:
            print("⚠️  No items found with CSS selectors, trying BeautifulSoup...")
            soup = BeautifulSoup(driver.page_source, 'html.parser')
            # Chercher des éléments qui pourraient contenir des avis
            potential_items = soup.find_all(['article', 'div', 'li'], class_=re.compile(r'avis|market|result|item', re.I))
            if potential_items:
                print(f"✅ Found {len(potential_items)} potential items with BeautifulSoup")
                # Pour chaque item, créer un élément Selenium temporaire
                for item in potential_items[:20]:  # Limiter à 20 résultats
                    try:
                        # Extraire directement avec BeautifulSoup
                        item_text = item.get_text(strip=True)
                        if len(item_text) > 50:  # Ignorer les éléments trop courts
                            title_elem = item.find(['h1', 'h2', 'h3', 'h4', 'h5'], class_=re.compile(r'title|titre', re.I))
                            title = title_elem.get_text(strip=True) if title_elem else item_text[:100]
                            
                            link_elem = item.find('a', href=True)
                            url = link_elem['href'] if link_elem else site.url
                            if url.startswith('/'):
                                url = f"{site.url.rstrip('/')}{url}"
                            
                            location_info = extract_location_from_text(item_text, config)
                            
                            new_results.append({
                                "site": site.name,
                                "keyword": keyword,
                                "title": title,
                                "description": item_text[:500],
                                "date_publication": None,
                                "date_limite": None,
                                "montant_estime": None,
                                "localisation": location_info["localisation"],
                                "region": location_info["region"],
                                "departement": location_info["departement"],
                                "url": url
                            })
                    except Exception as e:
                        print(f"⚠️  Error processing BeautifulSoup item: {e}")
                        continue
        
        # Traiter les éléments trouvés avec Selenium
        for idx, item_sel in enumerate(items_selenium[:20]):  # Limiter à 20 résultats par mot-clé
            if idx > 0:
                delay = random.uniform(2, 5)
                time.sleep(delay)
            
            result = scrape_public_market_item(item_sel, site, keyword, driver, config)
            if result:
                new_results.append(result)
                print(f"✅ [{idx+1}] Added: {result['title'][:60]}...")
        
    except Exception as e:
        print(f"❌ Fatal error scraping {site.name} with keyword '{keyword}': {e}")
    finally:
        if driver:
            driver.quit()
    
    print(f"\n{'='*60}", flush=True)
    print(f"📊 Scraped {len(new_results)} results from {site.name} with keyword '{keyword}'", flush=True)
    print(f"{'='*60}\n", flush=True)
    
    current_raw = state.get("raw_results", [])
    total_results = len(current_raw) + len(new_results)
    print(f"[SCRAPE_NODE] ✅ Terminé - {len(new_results)} nouveaux résultats (Total: {total_results})", flush=True)
    import sys
    sys.stdout.flush()
    
    return {
        "raw_results": current_raw + new_results,
        "current_keyword_index": keyword_index + 1
    }

def validate_mission_node(state: ScraperState) -> Dict[str, Any]:
    import sys
    config = state["config"]
    raw_results = state.get("raw_results", [])
    validated = []
    
    print(f"\n[VALIDATE_NODE] Début de la validation - {len(raw_results)} résultats à valider", flush=True)
    sys.stdout.flush()
    
    if not config.validation.use_ollama:
        print(f"[VALIDATE_NODE] ⚠️  Validation Ollama désactivée - Tous les résultats sont acceptés", flush=True)
        # Si pas de validation, garder tout
        for item in raw_results:
            item["validated"] = True
            item["validation_reason"] = "Validation disabled"
        return {"validated_results": raw_results}
    
    print(f"[VALIDATE_NODE] Connexion à Ollama ({config.validation.model})...", flush=True)
    try:
        llm = OllamaLLM(
            model=config.validation.model,
            base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        )
        print(f"[VALIDATE_NODE] ✅ Connexion à Ollama réussie", flush=True)
    except Exception as e:
        print(f"[VALIDATE_NODE] ❌ Erreur de connexion à Ollama: {e}", flush=True)
        raise
    
    print(f"\n{'='*60}", flush=True)
    print(f"🤖 Validating {len(raw_results)} results with Ollama ({config.validation.model})...", flush=True)
    print(f"{'='*60}\n", flush=True)
    sys.stdout.flush()
    
    for idx, item in enumerate(raw_results, 1):
        prompt = f"{config.validation.prompt}\n\nTitre du marché: {item.get('title', '')}\nDescription: {item.get('description', '')[:300]}\n\nRéponse (OUI/NON + explication):"
        try:
            response = llm.invoke(prompt)
            is_valid = response.strip().upper().startswith("OUI")
            
            item["validated"] = is_valid
            item["validation_reason"] = response.strip()
            
            if is_valid:
                validated.append(item)
                print(f"✅ [{idx}/{len(raw_results)}] ACCEPTED: {item.get('title', '')[:50]}")
                print(f"   Reason: {response.strip()[:100]}")
            else:
                print(f"❌ [{idx}/{len(raw_results)}] REJECTED: {item.get('title', '')[:50]}")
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

def filter_location_node(state: ScraperState) -> Dict[str, Any]:
    import sys
    config = state["config"]
    validated_results = state.get("validated_results", [])
    filtered = []
    
    print(f"\n[FILTER_LOCATION_NODE] Début du filtrage géographique - {len(validated_results)} résultats à filtrer", flush=True)
    sys.stdout.flush()
    
    target_regions = [r.lower() for r in config.search.location.regions]
    target_departments = config.search.location.departments
    
    print(f"\n{'='*60}", flush=True)
    print(f"📍 Filtering by location: {', '.join(config.search.location.regions)}", flush=True)
    print(f"   Departments: {', '.join(target_departments)}", flush=True)
    print(f"{'='*60}\n", flush=True)
    sys.stdout.flush()
    
    for idx, item in enumerate(validated_results, 1):
        region = item.get("region", "")
        departement = item.get("departement", "")
        localisation = item.get("localisation", "")
        
        # Vérifier si l'item correspond aux critères géographiques
        is_valid_location = False
        
        # Vérifier par département
        if departement and departement in target_departments:
            is_valid_location = True
        
        # Vérifier par région
        if region and region.lower() in target_regions:
            is_valid_location = True
        
        # Vérifier dans la localisation textuelle
        if localisation:
            localisation_lower = localisation.lower()
            for target_region in target_regions:
                if target_region in localisation_lower:
                    is_valid_location = True
                    break
            
            # Vérifier les départements dans le texte
            for dept in target_departments:
                if dept in localisation or f"({dept})" in localisation:
                    is_valid_location = True
                    break
        
        # Vérifier aussi dans la description si pas de localisation explicite
        if not is_valid_location:
            description = item.get("description", "").lower()
            for target_region in target_regions:
                if target_region in description:
                    is_valid_location = True
                    break
            
            for dept in target_departments:
                if dept in description or f"({dept})" in description:
                    is_valid_location = True
                    break
        
        if is_valid_location:
            filtered.append(item)
            print(f"✅ [{idx}] IN REGION: {item.get('title', '')[:40]} - {region or localisation or 'N/A'}")
        else:
            print(f"❌ [{idx}] OUT OF REGION: {item.get('title', '')[:40]} - {region or localisation or 'N/A'}")
    
    print(f"\n{'='*60}", flush=True)
    print(f"✅ Location filtering complete: {len(filtered)}/{len(validated_results)} in target regions", flush=True)
    print(f"{'='*60}\n", flush=True)
    
    print(f"[FILTER_LOCATION_NODE] ✅ Filtrage terminé - {len(filtered)}/{len(validated_results)} résultats dans les régions ciblées", flush=True)
    import sys
    sys.stdout.flush()
            
    return {"filtered_results": filtered}

def export_json_node(state: ScraperState) -> Dict[str, Any]:
    import sys
    filtered_results = state.get("filtered_results", [])
    config = state["config"]
    
    print(f"\n[EXPORT_NODE] Début de l'export - {len(filtered_results)} résultats à exporter", flush=True)
    sys.stdout.flush()
    
    # Créer une liste des URLs de recherche pour chaque combinaison site/mot-clé
    search_urls = {}
    for site in config.sites:
        for keyword in config.search.keywords:
            key = f"{site.name}_{keyword}"
            search_urls[key] = f"{site.search_url}{keyword.replace(' ', '+')}"
    
    output = {
        "search_keywords": config.search.keywords,
        "target_regions": config.search.location.regions,
        "target_departments": config.search.location.departments,
        "search_urls": search_urls,
        "total_count": len(filtered_results),
        "results": filtered_results
    }
    
    print(f"[EXPORT_NODE] Écriture dans results.json...", flush=True)
    try:
        with open("results.json", "w", encoding="utf-8") as f:
            json.dump(output, f, indent=4, ensure_ascii=False)
        print(f"[EXPORT_NODE] ✅ Export réussi vers results.json", flush=True)
    except Exception as e:
        print(f"[EXPORT_NODE] ❌ Erreur lors de l'export: {e}", flush=True)
        raise
    
    print(f"\n{'='*60}", flush=True)
    print(f"💾 Exported {len(filtered_results)} results to results.json", flush=True)
    print(f"{'='*60}\n", flush=True)
    sys.stdout.flush()
        
    return {"filtered_results": filtered_results}
