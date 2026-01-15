# Application Web de Scraping avec IA

Application complète de scraping de produits avec validation par IA, interface React moderne et architecture asynchrone.

## 🚀 Fonctionnalités

- **Scraping multi-sites** : Vinted, eBay, Leboncoin et extensible
- **Multi-mots-clés parallèle** : Recherche simultanée de plusieurs mots-clés
- **Validation IA** : Validation automatique des produits avec Ollama
- **Workers asynchrones** : Scraping parallèle optimisé
- **Temps réel** : Progression du scraping en temps réel via WebSocket
- **Interface moderne** : React avec TanStack Query et Table
- **Filtres avancés** : Filtrage par site, prix, texte et favoris
- **Double vue** : Tableau interactif et galerie d'images
- **Export CSV** : Export des résultats
- **Gestion favoris** : Marquer et filtrer les favoris

## 🏗️ Architecture

```
┌─────────────────┐
│  React Frontend │  (Port 3000)
│  - TanStack     │
│  - Tailwind CSS │
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   FastAPI API   │  (Port 8000)
│  - REST + WS    │
└────────┬────────┘
         │
         ├──────────┐
         ▼          ▼
┌──────────────┐  ┌──────────────┐
│  PostgreSQL  │  │  Redis Cache │
│  (Port 5432) │  │  (Port 6379) │
└──────────────┘  └──────────────┘
         │
         ▼
┌──────────────┐
│    Ollama    │  (Port 11434)
│  Validation  │
└──────────────┘
```

## 📦 Installation

### Prérequis

- Docker et Docker Compose
- Python 3.11+ (pour développement local)
- Node.js 20+ (pour développement local)

### Installation avec Docker (Recommandé)

1. Cloner le repository
```bash
git clone <repo>
cd Scrapping
```

2. Créer le fichier `.env`
```bash
cp .env.example .env
```

3. Lancer tous les services
```bash
docker-compose up -d
```

4. Initialiser la base de données
```bash
docker-compose exec backend python -m alembic upgrade head
```

5. (Optionnel) Migrer les données JSON existantes
```bash
docker-compose exec backend python scripts/migrate_json_to_db.py
```

6. Accéder à l'application
- Frontend : http://localhost:3000
- API : http://localhost:8000
- API Docs : http://localhost:8000/docs

### Installation en développement local

#### Backend

```bash
# Créer un environnement virtuel
python -m venv venv
source venv/bin/activate  # ou `venv\Scripts\activate` sur Windows

# Installer les dépendances
pip install -r requirements.txt

# Lancer PostgreSQL et Redis localement ou via Docker
docker-compose up -d postgres redis ollama

# Appliquer les migrations
alembic upgrade head

# Lancer le serveur
uvicorn src.app:app --reload
```

#### Frontend

```bash
cd frontend

# Installer les dépendances
npm install

# Lancer le serveur de développement
npm run dev
```

## 📖 Utilisation

### 1. Créer une nouvelle recherche

- Cliquez sur "Nouvelle recherche"
- Ajoutez un ou plusieurs mots-clés (ex: "Tortues ninja", "TMNT")
- Définissez la fourchette de prix
- Lancez la recherche

### 2. Suivre la progression

- La barre de progression s'affiche en temps réel
- Chaque site/mot-clé est traité en parallèle
- Les résultats apparaissent au fur et à mesure

### 3. Explorer les résultats

**Mode Tableau** :
- Tri par colonnes (prix, site, etc.)
- Actions rapides : favori, lien externe, suppression

**Mode Galerie** :
- Vue en grille avec images
- Clic pour afficher en lightbox
- Actions rapides sur chaque carte

### 4. Filtrer et exporter

- Filtrer par site, texte ou favoris uniquement
- Exporter les résultats en CSV
- Supprimer (soft delete) les résultats non pertinents

## 🔧 Configuration

### Sites de scraping

Modifier `config/sites_config.yaml` :

```yaml
sites:
  - url: "https://www.vinted.fr"
    name: "Vinted"
    search_url: "https://www.vinted.fr/catalog?search_text="
  - url: "https://www.ebay.fr"
    name: "Ebay"
    search_url: "https://www.ebay.fr/sch/i.html?_nkw="
```

### Validation Ollama

Modifier le prompt de validation :

```yaml
validation:
  use_ollama: true
  model: "ministral-3:8b-cloud"
  prompt: "Votre prompt de validation personnalisé"
```

### Workers asynchrones

Modifier le nombre de workers parallèles dans `.env` :

```
MAX_WORKERS=3  # Nombre de scrapers simultanés
```

## 🛠️ Développement

### Structure du projet

```
.
├── src/
│   ├── api/              # Routes FastAPI
│   ├── database/         # Modèles et repositories
│   ├── scraper/          # Scrapers asynchrones
│   ├── services/         # Services métier
│   └── app.py            # Application FastAPI
├── frontend/
│   └── src/
│       ├── components/   # Composants React
│       ├── pages/        # Pages
│       ├── hooks/        # Hooks personnalisés
│       └── lib/          # API client
├── migrations/           # Migrations Alembic
├── config/              # Configuration
└── docker-compose.yml
```

### Ajouter un nouveau site

1. Ajouter le site dans `config/sites_config.yaml` :
```yaml
- url: "https://www.example.com"
  name: "Example"
  search_url: "https://www.example.com/search?q="
```

2. Créer une fonction de scraping dans `src/scraper/async_scraper.py` :
```python
def _scrape_example(driver, site: SiteConfig) -> List[Dict[str, Any]]:
    # Votre logique de scraping ici
    pass
```

3. Adapter le dispatcher dans `_scrape_site_sync()` :
```python
elif "example" in site.url.lower():
    results = _scrape_example(driver, site)
```

**Sites actuellement supportés** :
- ✅ Vinted
- ✅ eBay
- ✅ Leboncoin

### Commandes utiles

```bash
# Migrations
alembic revision --autogenerate -m "Description"
alembic upgrade head

# Tests
pytest

# Build frontend
cd frontend && npm run build

# Logs Docker
docker-compose logs -f backend
```

## 📊 API Endpoints

### Recherches
- `POST /api/searches` - Créer une recherche
- `GET /api/searches` - Liste des recherches
- `GET /api/searches/{id}` - Détails d'une recherche
- `DELETE /api/searches/{id}` - Supprimer une recherche

### Résultats
- `GET /api/results?search_id=...` - Liste des résultats
- `PATCH /api/results/{id}/favorite` - Toggle favori
- `PATCH /api/results/{id}/delete` - Soft delete
- `GET /api/results/export` - Export CSV

### WebSocket
- `WS /ws/scraping/{search_id}` - Notifications temps réel

## 🐛 Dépannage

### Le scraping échoue

- Vérifier que Chrome est installé dans le container
- Augmenter les délais dans `async_scraper.py`
- Vérifier les logs : `docker-compose logs backend`

### Ollama ne répond pas

- Vérifier que le service est démarré : `docker-compose ps ollama`
- Télécharger le modèle : `docker-compose exec ollama ollama pull ministral-3:8b-cloud`

### Problèmes de connexion WebSocket

- Vérifier la configuration du proxy nginx
- Tester la connexion : `wscat -c ws://localhost:8000/ws/scraping/test`

## 📝 License

MIT

## 👥 Contribution

Les contributions sont les bienvenues ! Ouvrez une issue ou une PR.
