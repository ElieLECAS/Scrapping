"""Scraper asynchrone adapté du code existant"""
import asyncio
import time
import random
from typing import List, Dict, Any
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from fake_useragent import UserAgent
import os

from src.config.loader import SiteConfig, PriceRange, ValidationConfig
from langchain_ollama import OllamaLLM


async def scrape_site_async(
    site: SiteConfig,
    keyword: str,
    price_range: PriceRange,
    currency: str,
    validation_config: ValidationConfig
) -> List[Dict[str, Any]]:
    """
    Scraper un site de manière asynchrone (Selenium tourne dans un executor)
    
    Args:
        site: Configuration du site
        keyword: Mot-clé à rechercher
        price_range: Fourchette de prix
        currency: Devise
        validation_config: Configuration de validation
    
    Returns:
        Liste des résultats validés et filtrés
    """
    # Exécuter le scraping Selenium dans un executor (car Selenium n'est pas async)
    loop = asyncio.get_event_loop()
    raw_results = await loop.run_in_executor(
        None, 
        _scrape_site_sync,
        site,
        keyword
    )
    
    # Validation avec Ollama si configuré
    if validation_config.use_ollama and raw_results:
        validated_results = await _validate_results_async(
            raw_results, 
            validation_config
        )
    else:
        validated_results = raw_results
    
    # Filtrage par prix
    filtered_results = _filter_by_price(validated_results, price_range, currency)
    
    return filtered_results


def _scrape_site_sync(site: SiteConfig, keyword: str) -> List[Dict[str, Any]]:
    """
    Fonction synchrone de scraping (réutilise la logique existante)
    """
    search_url = f"{site.search_url}{keyword.replace(' ', '+')}"
    
    print(f"\n{'='*60}")
    print(f"🔍 Scraping {site.name}: {search_url}")
    print(f"{'='*60}\n")
    
    # Délai aléatoire avant de commencer
    delay = random.uniform(3, 8)
    print(f"⏳ Waiting {delay:.1f} seconds before scraping {site.name}...")
    time.sleep(delay)
    
    results = []
    driver = None
    
    try:
        driver = _get_selenium_driver()
        driver.get(search_url)
        time.sleep(5)
        
        print(f"✅ Page loaded for {site.name}")
        
        if "vinted" in site.url.lower():
            results = _scrape_vinted(driver, site)
        elif "ebay" in site.url.lower():
            results = _scrape_ebay(driver, site)
        elif "leboncoin" in site.url.lower():
            results = _scrape_leboncoin(driver, site)
        
    except Exception as e:
        print(f"❌ Fatal error scraping {site.name}: {e}")
    finally:
        if driver:
            driver.quit()
    
    print(f"\n{'='*60}")
    print(f"📊 Scraped {len(results)} products from {site.name}")
    print(f"{'='*60}\n")
    
    return results


def _get_selenium_driver():
    """Configure et retourne un driver Selenium"""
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
    
    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)
    return driver


def _scrape_vinted(driver, site: SiteConfig) -> List[Dict[str, Any]]:
    """Scrape Vinted (logique réutilisée)"""
    results = []
    
    try:
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.TAG_NAME, "article"))
        )
        print("✅ Articles detected on Vinted")
    except Exception as e:
        print(f"⚠️  Timeout waiting for Vinted articles: {e}")
    
    # Scroll progressif
    for i in range(3):
        driver.execute_script(f"window.scrollTo(0, {1000 * (i + 1)});")
        time.sleep(1.5)
    
    items_selenium = driver.find_elements(By.TAG_NAME, "article")
    print(f"📦 Found {len(items_selenium)} article elements on Vinted")
    
    for idx, item_sel in enumerate(items_selenium[:30]):
        if idx > 0:
            delay = random.uniform(2, 5)
            time.sleep(delay)
        
        try:
            full_text = item_sel.text
            
            # Extraire titre
            title = ""
            lines = full_text.split('\n')
            for line in lines:
                clean_line = line.strip()
                if (len(clean_line) > 10 and 
                    '€' not in clean_line and 
                    not clean_line.replace(' ', '').replace(',', '').isdigit() and
                    'Taille' not in clean_line and
                    'état' not in clean_line and
                    'incl' not in clean_line):
                    title = clean_line
                    break
            
            # Extraire prix
            price = ""
            price_elems = item_sel.find_elements(By.XPATH, ".//*[contains(text(), '€')]")
            for elem in price_elems:
                text = elem.text.strip()
                if '€' in text and len(text) < 20:
                    price = text
                    break
            
            # Extraire URL
            url = site.url
            try:
                link_elem = item_sel.find_element(By.XPATH, ".//ancestor::a[1] | .//a[1]")
                href = link_elem.get_attribute('href')
                if href:
                    url = href if href.startswith('http') else f"https://www.vinted.fr{href}"
            except:
                pass
            
            # Extraire image
            image_url = ""
            try:
                img_elem = item_sel.find_element(By.TAG_NAME, "img")
                image_url = img_elem.get_attribute('src') or img_elem.get_attribute('data-src') or ""
            except:
                pass
            
            if title and price and len(title) > 5:
                results.append({
                    "site": site.name,
                    "title": title,
                    "price_raw": price,
                    "url": url,
                    "image_url": image_url,
                    "description": full_text[:300] if full_text else ""
                })
                
        except Exception as e:
            print(f"❌ Error parsing Vinted item {idx+1}: {e}")
            continue
    
    return results


def _scrape_ebay(driver, site: SiteConfig) -> List[Dict[str, Any]]:
    """Scrape eBay avec sélecteurs améliorés et meilleure extraction"""
    results = []
    
    print("⏳ Waiting for eBay page to fully load...")
    time.sleep(8)  # Attente plus longue pour eBay
    
    # Scroll progressif pour charger plus de contenu
    print("📜 Scrolling to load more items...")
    for i in range(5):
        driver.execute_script(f"window.scrollTo(0, {1500 * (i + 1)});")
        time.sleep(2)
    
    # Essayer plusieurs sélecteurs CSS pour eBay
    items_selenium = []
    selectors = [
        "li.s-item",
        ".s-item",
        "li[class*='s-item']",
        "div.srp-river-results li",
        "ul.srp-results li",
        "[data-view='mi:1686|iid']"
    ]
    
    print("🔍 Searching for eBay items with multiple selectors...")
    for selector in selectors:
        try:
            items_selenium = driver.find_elements(By.CSS_SELECTOR, selector)
            if len(items_selenium) > 1:  # Au moins 2 items
                print(f"✅ Found {len(items_selenium)} items with selector: {selector}")
                break
        except Exception as e:
            print(f"⚠️  Selector {selector} failed: {e}")
            continue
    
    if len(items_selenium) == 0:
        print("⚠️  No items found with CSS selectors, trying XPath...")
        try:
            items_selenium = driver.find_elements(By.XPATH, "//li[contains(@class, 's-item')]")
            print(f"✅ Found {len(items_selenium)} items with XPath")
        except:
            print("❌ XPath also failed")
    
    print(f"📦 Processing {min(len(items_selenium), 40)} items from eBay...")
    
    for idx, item_sel in enumerate(items_selenium[:40]):  # Augmenté à 40 résultats
        if idx > 0 and idx % 10 == 0:
            print(f"   ⏳ Processed {idx} items...")
        
        try:
            # Essayer d'extraire avec des sélecteurs CSS spécifiques d'abord
            title = ""
            price = ""
            url = site.url
            image_url = ""
            
            # Méthode 1: Sélecteurs CSS spécifiques
            try:
                # Titre avec sélecteurs spécifiques eBay
                title_selectors = [
                    ".s-item__title",
                    "h3.s-item__title",
                    "[class*='s-item__title']",
                    ".s-item__title--has-tags"
                ]
                for sel in title_selectors:
                    try:
                        title_elem = item_sel.find_element(By.CSS_SELECTOR, sel)
                        title = title_elem.text.strip()
                        if title and len(title) > 10:
                            break
                    except:
                        continue
                
                # Prix avec sélecteurs spécifiques
                price_selectors = [
                    ".s-item__price",
                    "span.s-item__price",
                    "[class*='s-item__price']"
                ]
                for sel in price_selectors:
                    try:
                        price_elem = item_sel.find_element(By.CSS_SELECTOR, sel)
                        price = price_elem.text.strip()
                        if price and ('EUR' in price or '€' in price or 'Fr' in price):
                            break
                    except:
                        continue
                
                # URL
                link_selectors = [
                    "a.s-item__link",
                    ".s-item__link",
                    "a[href*='ebay']"
                ]
                for sel in link_selectors:
                    try:
                        link_elem = item_sel.find_element(By.CSS_SELECTOR, sel)
                        href = link_elem.get_attribute('href')
                        if href and 'ebay' in href:
                            url = href.split('?')[0]  # Nettoyer les paramètres de tracking
                            break
                    except:
                        continue
                
                # Image - extraction améliorée pour eBay avec tous les attributs possibles
                img_selectors = [
                    "img.s-item__image-img",
                    ".s-item__image-wrapper img",
                    ".s-item__image img",
                    "img[class*='s-item__image']",
                    "div.image-treatment img",
                    "img"  # Fallback général
                ]
                for sel in img_selectors:
                    try:
                        img_elems = item_sel.find_elements(By.CSS_SELECTOR, sel)
                        for img_elem in img_elems:
                            # Essayer TOUS les attributs d'image possibles
                            image_url = (
                                img_elem.get_attribute('src') or 
                                img_elem.get_attribute('data-src') or 
                                img_elem.get_attribute('data-lazy') or
                                img_elem.get_attribute('data-original') or
                                img_elem.get_attribute('srcset') or
                                ""
                            )
                            
                            # Si srcset, prendre la première URL
                            if 'srcset' in str(image_url) or ',' in str(image_url):
                                image_url = image_url.split(',')[0].split(' ')[0]
                            
                            # Nettoyer et valider l'URL d'image
                            if image_url and ('http' in str(image_url)):
                                # Éviter les images placeholder et les très petites images
                                if all(x not in image_url for x in ['s-l140', 's-l64', 's-l50', 's-l32', 'placeholder', '1x1']):
                                    # C'est une vraie image !
                                    break
                        
                        if image_url and 'http' in str(image_url):
                            break
                    except Exception as e:
                        continue
                
                # Si toujours pas d'image, essayer une dernière fois avec une recherche plus large
                if not image_url or 'http' not in str(image_url):
                    try:
                        all_imgs = item_sel.find_elements(By.TAG_NAME, "img")
                        for img in all_imgs:
                            src = img.get_attribute('src') or img.get_attribute('data-src') or ""
                            if src and 'http' in src and all(x not in src for x in ['placeholder', '1x1', 's-l32']):
                                image_url = src
                                break
                    except:
                        pass
                        
            except Exception as e:
                print(f"⚠️  CSS extraction failed for item {idx+1}: {e}")
            
            # Méthode 2 (fallback): Extraction depuis le texte
            if not title or not price:
                try:
                    full_text = item_sel.text
                    lines = full_text.split('\n')
                    
                    # Titre (si pas trouvé avec CSS)
                    if not title:
                        for line in lines:
                            clean_line = line.strip()
                            if (len(clean_line) > 15 and 
                                'EUR' not in clean_line and 
                                '€' not in clean_line and
                                'Fr' not in clean_line and
                                'Achat' not in clean_line and
                                'Livraison' not in clean_line and
                                'Neuf' not in clean_line and
                                'Occasion' not in clean_line):
                                title = clean_line
                                break
                    
                    # Prix (si pas trouvé avec CSS)
                    if not price:
                        for line in lines:
                            if ('EUR' in line or '€' in line or 'Fr' in line) and len(line.strip()) < 30:
                                price = line.strip()
                                break
                except Exception as e:
                    print(f"⚠️  Text extraction failed for item {idx+1}: {e}")
            
            # Validation et nettoyage
            if title:
                # Nettoyer le titre
                skip_titles = ["Shop on eBay", "Ouvrir dans une nouvelle fenêtre", "Publicité"]
                if any(skip in title for skip in skip_titles):
                    continue
                
                # Nettoyer le titre des tags HTML potentiels
                title = title.replace("Nouvelle annonce", "").strip()
            
            if not title or len(title) < 10:
                continue
            
            if not price:
                continue
            
            # Debug: afficher si l'image est présente
            if not image_url:
                print(f"⚠️  No image found for: {title[:40]}")
            
            # Ajouter le résultat
            results.append({
                "site": site.name,
                "title": title,
                "price_raw": price,
                "url": url,
                "image_url": image_url,
                "description": title  # Utiliser le titre comme description pour eBay
            })
            
            if len(results) % 5 == 0:
                print(f"✅ {len(results)} valid products extracted so far...")
                
        except Exception as e:
            print(f"❌ Error parsing eBay item {idx+1}: {e}")
            continue
    
    print(f"🎉 eBay scraping complete: {len(results)} products extracted")
    return results


def _scrape_leboncoin(driver, site: SiteConfig) -> List[Dict[str, Any]]:
    """Scrape Leboncoin avec gestion de leur structure dynamique"""
    results = []
    
    print("⏳ Waiting for Leboncoin page to fully load...")
    time.sleep(10)  # Leboncoin utilise beaucoup de JS
    
    # Scroll progressif pour charger le contenu dynamique
    print("📜 Scrolling to load more items...")
    for i in range(6):
        driver.execute_script(f"window.scrollTo(0, {1200 * (i + 1)});")
        time.sleep(2.5)
    
    # Essayer plusieurs sélecteurs pour Leboncoin
    items_selenium = []
    selectors = [
        "div[data-qa-id='aditem_container']",
        "a[data-qa-id='aditem_container']",
        "[data-qa-id='aditem_container']",
        "div[data-test-id='ad']",
        "a.styles_adCard__2YFTi",
        "div.styles_adCard__2YFTi"
    ]
    
    print("🔍 Searching for Leboncoin items with multiple selectors...")
    for selector in selectors:
        try:
            items_selenium = driver.find_elements(By.CSS_SELECTOR, selector)
            if len(items_selenium) > 1:
                print(f"✅ Found {len(items_selenium)} items with selector: {selector}")
                break
        except Exception as e:
            print(f"⚠️  Selector {selector} failed: {e}")
            continue
    
    if len(items_selenium) == 0:
        print("⚠️  No items found with CSS selectors, trying XPath...")
        try:
            items_selenium = driver.find_elements(By.XPATH, "//div[contains(@data-qa-id, 'aditem')]")
            print(f"✅ Found {len(items_selenium)} items with XPath")
        except:
            print("❌ XPath also failed")
    
    print(f"📦 Processing {min(len(items_selenium), 40)} items from Leboncoin...")
    
    for idx, item_sel in enumerate(items_selenium[:40]):
        if idx > 0 and idx % 10 == 0:
            print(f"   ⏳ Processed {idx} items...")
        
        try:
            title = ""
            price = ""
            url = site.url
            image_url = ""
            
            # Méthode 1: Sélecteurs CSS spécifiques Leboncoin
            try:
                # Titre
                title_selectors = [
                    "p[data-qa-id='aditem_title']",
                    "[data-qa-id='aditem_title']",
                    "div[title]",
                    "p.styles_title__3jXL_",
                    "h2",
                    "p[class*='title']"
                ]
                for sel in title_selectors:
                    try:
                        title_elem = item_sel.find_element(By.CSS_SELECTOR, sel)
                        title = title_elem.text.strip()
                        if not title:  # Si le texte est vide, essayer l'attribut title
                            title = title_elem.get_attribute('title') or ""
                        if title and len(title) > 5:
                            break
                    except:
                        continue
                
                # Prix
                price_selectors = [
                    "p[data-qa-id='aditem_price']",
                    "[data-qa-id='aditem_price']",
                    "span[data-qa-id='aditem_price']",
                    "p.styles_price__2FQnA",
                    "span[class*='price']",
                    "div[class*='price']"
                ]
                for sel in price_selectors:
                    try:
                        price_elem = item_sel.find_element(By.CSS_SELECTOR, sel)
                        price = price_elem.text.strip()
                        if price and ('€' in price or 'EUR' in price):
                            break
                    except:
                        continue
                
                # URL
                try:
                    # L'élément lui-même peut être un lien
                    if item_sel.tag_name == 'a':
                        href = item_sel.get_attribute('href')
                    else:
                        # Sinon chercher un lien à l'intérieur
                        link_elem = item_sel.find_element(By.CSS_SELECTOR, "a")
                        href = link_elem.get_attribute('href')
                    
                    if href and 'leboncoin.fr' in href:
                        url = href.split('?')[0]  # Nettoyer les paramètres
                except:
                    pass
                
                # Image
                img_selectors = [
                    "img[data-qa-id='aditem_thumbnail']",
                    "[data-qa-id='aditem_thumbnail']",
                    "img.styles_image__3KSWO",
                    "img[class*='thumbnail']",
                    "picture img",
                    "span img"
                ]
                for sel in img_selectors:
                    try:
                        img_elem = item_sel.find_element(By.CSS_SELECTOR, sel)
                        image_url = (
                            img_elem.get_attribute('src') or 
                            img_elem.get_attribute('data-src') or
                            img_elem.get_attribute('data-lazy-src') or
                            ""
                        )
                        if image_url and 'http' in image_url:
                            # Éviter les images par défaut/placeholder
                            if 'default' not in image_url.lower() and 'placeholder' not in image_url.lower():
                                break
                    except:
                        continue
                        
            except Exception as e:
                print(f"⚠️  CSS extraction failed for item {idx+1}: {e}")
            
            # Méthode 2 (fallback): Extraction depuis le texte
            if not title or not price:
                try:
                    full_text = item_sel.text
                    lines = [line.strip() for line in full_text.split('\n') if line.strip()]
                    
                    # Le titre est généralement la première ligne substantielle
                    if not title and len(lines) > 0:
                        for line in lines:
                            if len(line) > 10 and '€' not in line and 'Aujourd' not in line:
                                title = line
                                break
                    
                    # Le prix contient €
                    if not price:
                        for line in lines:
                            if '€' in line and len(line) < 20:
                                price = line
                                break
                except Exception as e:
                    print(f"⚠️  Text extraction failed for item {idx+1}: {e}")
            
            # Validation
            if not title or len(title) < 5:
                continue
            
            if not price:
                # Leboncoin peut avoir des annonces sans prix (gratuit, à débattre)
                price = "Prix non spécifié"
            
            # Ajouter le résultat
            results.append({
                "site": site.name,
                "title": title,
                "price_raw": price,
                "url": url,
                "image_url": image_url,
                "description": title  # Utiliser le titre comme description
            })
            
            if len(results) % 5 == 0:
                print(f"✅ {len(results)} valid products extracted so far...")
                
        except Exception as e:
            print(f"❌ Error parsing Leboncoin item {idx+1}: {e}")
            continue
    
    print(f"🎉 Leboncoin scraping complete: {len(results)} products extracted")
    return results


async def _validate_results_async(
    results: List[Dict[str, Any]], 
    validation_config: ValidationConfig
) -> List[Dict[str, Any]]:
    """Valider les résultats avec Ollama de manière asynchrone"""
    if not results:
        return []
    
    llm = OllamaLLM(
        model=validation_config.model,
        base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    )
    
    validated = []
    
    # Créer les tâches de validation
    tasks = []
    for item in results:
        task = _validate_single_result(llm, item, validation_config.prompt)
        tasks.append(task)
    
    # Exécuter toutes les validations en parallèle
    validation_results = await asyncio.gather(*tasks, return_exceptions=True)
    
    for item, (is_valid, reason) in zip(results, validation_results):
        if isinstance((is_valid, reason), Exception):
            # En cas d'erreur, garder quand même
            item["validated"] = True
            item["validation_reason"] = f"Validation error"
            validated.append(item)
        else:
            item["validated"] = is_valid
            item["validation_reason"] = reason
            if is_valid:
                validated.append(item)
    
    return validated


async def _validate_single_result(llm, item: Dict[str, Any], prompt: str) -> tuple:
    """Valider un seul résultat"""
    loop = asyncio.get_event_loop()
    
    full_prompt = f"{prompt}\n\nArticle: {item['title']}\nDescription: {item.get('description', '')[:200]}\n\nRéponse (OUI/NON + explication):"
    
    try:
        response = await loop.run_in_executor(None, llm.invoke, full_prompt)
        is_valid = response.strip().upper().startswith("OUI")
        return (is_valid, response.strip())
    except Exception as e:
        return (True, f"Validation error: {str(e)}")


def _filter_by_price(
    results: List[Dict[str, Any]], 
    price_range: PriceRange,
    currency: str
) -> List[Dict[str, Any]]:
    """Filtrer les résultats par prix"""
    filtered = []
    
    for item in results:
        price_str = item.get("price_raw", "")
        
        # Gérer les cas spéciaux (Leboncoin)
        if "non spécifié" in price_str.lower() or "gratuit" in price_str.lower():
            # Pour les prix non spécifiés, on met 0 et on inclut si min_price <= 0
            item["price"] = 0.0
            item["currency"] = currency
            if price_range.min <= 0:
                filtered.append(item)
            continue
        
        try:
            clean_price = "".join(c for c in price_str if c.isdigit() or c in ".,")
            clean_price = clean_price.replace(",", ".")
            price_val = float(clean_price)
            
            item["price"] = price_val
            item["currency"] = currency
            
            if price_range.min <= price_val <= price_range.max:
                filtered.append(item)
        except Exception as e:
            # Si on ne peut pas parser le prix, on skip
            print(f"⚠️  Could not parse price '{price_str}': {e}")
            pass
    
    return filtered
