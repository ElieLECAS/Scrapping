#!/bin/bash

# Script de configuration initiale

echo "🚀 Configuration de l'application de scraping..."

# Vérifier que Docker est installé
if ! command -v docker &> /dev/null; then
    echo "❌ Docker n'est pas installé. Veuillez l'installer d'abord."
    exit 1
fi

# Vérifier que Docker Compose est installé
if ! command -v docker-compose &> /dev/null; then
    echo "❌ Docker Compose n'est pas installé. Veuillez l'installer d'abord."
    exit 1
fi

# Créer le fichier .env s'il n'existe pas
if [ ! -f .env ]; then
    echo "📝 Création du fichier .env..."
    cp env.example .env
    echo "✅ Fichier .env créé"
else
    echo "✓ Fichier .env existe déjà"
fi

# Lancer les services Docker
echo "🐳 Lancement des services Docker..."
docker-compose up -d

# Attendre que PostgreSQL soit prêt
echo "⏳ Attente de PostgreSQL..."
sleep 10

# Appliquer les migrations
echo "📊 Application des migrations de base de données..."
docker-compose exec -T backend alembic upgrade head

# Télécharger le modèle Ollama
echo "🤖 Téléchargement du modèle Ollama (cela peut prendre du temps)..."
docker-compose exec -T ollama ollama pull ministral-3:8b-cloud

echo ""
echo "✅ Configuration terminée avec succès!"
echo ""
echo "🌐 L'application est accessible à:"
echo "   - Frontend: http://localhost:3000"
echo "   - Backend API: http://localhost:8000"
echo "   - API Docs: http://localhost:8000/docs"
echo ""
echo "📖 Consultez le README.md pour plus d'informations"
