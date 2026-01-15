# 🚀 Démarrage Rapide

Guide pour lancer l'application en 5 minutes.

## ⚡ Installation Express

```bash
# 1. Cloner/accéder au projet
cd /chemin/vers/Scrapping

# 2. Lancer tous les services
docker-compose up -d --build

# 3. Initialiser la base de données
docker-compose exec backend alembic upgrade head

# 4. (Optionnel) Migrer les données JSON existantes
docker-compose exec backend python scripts/migrate_json_to_db.py
```

## 🌐 Accès à l'application

- **Frontend** : http://localhost:3000
- **API Backend** : http://localhost:8000
- **Documentation API** : http://localhost:8000/docs

## 📝 Première recherche

1. Ouvrez http://localhost:3000
2. Cliquez sur "Nouvelle recherche"
3. Remplissez le formulaire :
   - **Mots-clés** : "iPhone 13" (ou autre produit populaire)
   - **Prix min** : 0€
   - **Prix max** : 500€
4. Cliquez sur "Lancer la recherche"
5. Observez la progression en temps réel ! 🎉

## 🎯 Sites scrapés

- ✅ **Vinted** (~30-45s) - Vêtements/accessoires
- ✅ **eBay** (~45-60s) - Marketplace général
- ✅ **Leboncoin** (~60-90s) - Petites annonces

## 🔧 Commandes utiles

```bash
# Voir les logs du backend
docker-compose logs -f backend

# Redémarrer un service
docker-compose restart backend

# Arrêter tous les services
docker-compose down

# Voir l'état des services
docker-compose ps
```

## ⚙️ Configuration rapide

### Modifier les sites

Éditez `config/sites_config.yaml` :

```yaml
sites:
  - url: "https://www.vinted.fr"
    name: "Vinted"
    search_url: "https://www.vinted.fr/catalog?search_text="
```

### Modifier le prompt de validation IA

Dans `config/sites_config.yaml` :

```yaml
validation:
  use_ollama: true
  model: "ministral-3:8b-cloud"
  prompt: "Votre prompt personnalisé ici"
```

### Désactiver la validation IA

```yaml
validation:
  use_ollama: false  # ← Changer à false
```

## 🐛 Dépannage rapide

### Le frontend ne charge pas
```bash
docker-compose restart frontend
# Puis attendez 30 secondes et rechargez http://localhost:3000
```

### Le backend ne répond pas
```bash
docker-compose logs backend | tail -50
# Vérifiez les erreurs
```

### PostgreSQL - Port déjà utilisé
Le docker-compose utilise le port **5433** pour éviter les conflits avec une installation locale de PostgreSQL.

### Pas de résultats
1. Vérifiez les logs : `docker-compose logs backend`
2. Essayez avec un mot-clé très populaire : "iPhone", "PS5"
3. Augmentez la plage de prix : 0-1000€

## 💡 Astuces

### Recherche multi-mots-clés
Cliquez sur "+ Ajouter un mot-clé" pour chercher plusieurs termes simultanément :
- "iPhone 13"
- "iPhone 14"
- "iPhone 15"

Les doublons sont automatiquement supprimés ! 🔄

### Vue galerie vs tableau
- **Tableau** : Meilleur pour comparer les prix
- **Galerie** : Meilleur pour voir les images

Basculez avec les boutons en haut à droite.

### Filtres avancés
- Filtrez par **site** (Vinted, eBay, Leboncoin)
- Recherche **texte** dans titres/descriptions
- Afficher seulement les **favoris** ⭐

### Export CSV
Cliquez sur "Export CSV" pour télécharger tous les résultats dans Excel.

## 📊 Performances

| Action | Temps | Notes |
|--------|-------|-------|
| Build initial | ~5-10 min | Télécharge toutes les dépendances |
| Démarrage | ~30 sec | Après le premier build |
| Recherche 1 mot-clé | ~2-3 min | Les 3 sites en parallèle |
| Recherche 3 mots-clés | ~3-5 min | Avec déduplication |

## 🆘 Besoin d'aide ?

1. Consultez le [README.md](README.md) complet
2. Consultez [SITES_CONFIGURATION.md](docs/SITES_CONFIGURATION.md) pour les détails des scrapers
3. Vérifiez les logs : `docker-compose logs`

## 🎉 C'est parti !

Vous êtes prêt à scraper ! Bonne recherche ! 🚀
