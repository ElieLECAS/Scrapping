# Configuration des Sites de Scraping

Ce document explique comment configurer et optimiser le scraping pour chaque site supporté.

## 🎯 Sites Supportés

### 1. Vinted
**URL** : https://www.vinted.fr  
**Type** : Vêtements et accessoires d'occasion  
**Particularités** :
- Utilise des balises `<article>` pour les produits
- Scroll progressif pour charger plus d'éléments
- Validation stricte des titres (évite les metadata)

**Sélecteurs CSS** :
- Items : `article`
- Titre : Extraction intelligente du texte (évite prix, taille, etc.)
- Prix : `*[contains(text(), '€')]`
- Image : `img[src]` ou `img[data-src]`

**Optimisations** :
- Délai entre items : 5-15 secondes (randomisé)
- Scroll : 3 fois × 1000px
- Max résultats : 30

### 2. eBay
**URL** : https://www.ebay.fr  
**Type** : Place de marché internationale  
**Particularités** :
- Structure complexe avec plusieurs variantes CSS
- Images lazy-loaded
- URLs avec tracking (nettoyées automatiquement)

**Sélecteurs CSS** :
- Items : `li.s-item`, `.s-item`, `[class*='s-item']`
- Titre : `.s-item__title`, `h3.s-item__title`
- Prix : `.s-item__price`, `span.s-item__price`
- Lien : `a.s-item__link`, `.s-item__link`
- Image : `img.s-item__image-img`, `.s-item__image-wrapper img`

**Optimisations** :
- Attente : 8 secondes
- Scroll : 5 fois × 1500px
- Max résultats : 40
- Filtrage des placeholders (s-l140, s-l64)

### 3. Leboncoin
**URL** : https://www.leboncoin.fr  
**Type** : Petites annonces françaises  
**Particularités** :
- Chargement dynamique intense (beaucoup de JavaScript)
- Prix parfois non spécifiés (gratuit, à débattre)
- Structure évolutive (plusieurs variantes)

**Sélecteurs CSS** :
- Items : `div[data-qa-id='aditem_container']`, `a[data-qa-id='aditem_container']`
- Titre : `p[data-qa-id='aditem_title']`, `[data-qa-id='aditem_title']`
- Prix : `p[data-qa-id='aditem_price']`, `[data-qa-id='aditem_price']`
- Image : `img[data-qa-id='aditem_thumbnail']`

**Optimisations** :
- Attente : 10 secondes (le plus long)
- Scroll : 6 fois × 1200px
- Max résultats : 40
- Support prix "non spécifié"

## ⚙️ Configuration Globale

### Dans `config/sites_config.yaml`

```yaml
sites:
  - url: "https://www.vinted.fr"
    name: "Vinted"
    search_url: "https://www.vinted.fr/catalog?search_text="
  
  - url: "https://www.ebay.fr"
    name: "Ebay"
    search_url: "https://www.ebay.fr/sch/i.html?_nkw="
  
  - url: "https://www.leboncoin.fr"
    name: "Leboncoin"
    search_url: "https://www.leboncoin.fr/recherche?text="

search:
  query: "Tortues ninja"
  price_range:
    min: 1
    max: 60
  currency: "EUR"

validation:
  use_ollama: true
  model: "ministral-3:8b-cloud"
  prompt: "Votre prompt de validation personnalisé"
```

## 🔧 Personnalisation Avancée

### Modifier les délais de scraping

Dans `src/scraper/async_scraper.py`, ajustez :

```python
# Délai initial
time.sleep(8)  # Augmenter si la page charge lentement

# Délai entre scroll
time.sleep(2)  # Augmenter pour sites lents

# Délai entre items
delay = random.uniform(5, 15)  # Augmenter pour éviter détection
```

### Ajouter plus de sélecteurs

Si un site change sa structure, ajoutez des sélecteurs de fallback :

```python
selectors = [
    ".nouveau-selecteur",  # Nouveau
    ".ancien-selecteur",   # Fallback
    "[data-qa-id='item']"  # Fallback 2
]
```

### Augmenter le nombre de résultats

```python
for idx, item_sel in enumerate(items_selenium[:40]):  # Changer 40
```

⚠️ **Attention** : Plus de résultats = plus de temps = plus de risque de détection

## 🛡️ Bonnes Pratiques Anti-Détection

### 1. User-Agent rotatif
✅ Déjà implémenté via `fake-useragent`

### 2. Délais randomisés
✅ Délais aléatoires entre items (5-15 secondes)

### 3. Scroll progressif
✅ Scroll naturel pour simuler comportement humain

### 4. Headless mode
✅ Chrome en mode headless pour performance

### 5. À considérer pour le futur
- [ ] Proxy rotation
- [ ] Cookies persistants
- [ ] Résolution CAPTCHA
- [ ] Limiter requêtes par heure

## 📊 Performance

| Site | Temps moyen | Résultats typiques | Taux réussite |
|------|-------------|-------------------|---------------|
| Vinted | ~30-45s | 20-30 | ~95% |
| eBay | ~45-60s | 30-40 | ~90% |
| Leboncoin | ~60-90s | 20-40 | ~85% |

*Temps pour un mot-clé sur un site*

## 🐛 Dépannage

### Le scraping échoue

1. **Vérifier les logs** :
```bash
docker-compose logs backend | grep -i "site_name"
```

2. **Augmenter les délais** dans `async_scraper.py`

3. **Tester manuellement** l'URL de recherche dans un navigateur

4. **Vérifier les sélecteurs CSS** avec les DevTools du navigateur

### Pas de résultats

1. Le site a peut-être changé sa structure → Mettre à jour les sélecteurs
2. Le site bloque le scraping → Augmenter les délais
3. Le mot-clé ne donne aucun résultat → Tester avec un mot-clé populaire

### Images manquantes

1. Vérifier les attributs d'image : `src`, `data-src`, `data-lazy`, etc.
2. Certains sites lazy-load les images → Augmenter scroll et délais
3. Vérifier les logs pour voir quelle URL d'image est extraite

## 🚀 Optimisations Futures

- [ ] Cache des résultats pour éviter re-scraping
- [ ] Scraping incrémental (nouveautés seulement)
- [ ] API officielles quand disponibles
- [ ] Machine Learning pour détecter patterns
- [ ] Monitoring automatique des changements de structure
