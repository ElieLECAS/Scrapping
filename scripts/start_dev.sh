#!/bin/bash

# Script pour lancer l'application en mode développement

echo "🚀 Démarrage de l'application en mode développement..."

# Lancer PostgreSQL, Redis et Ollama
echo "🐳 Lancement des services de base..."
docker-compose up -d postgres redis ollama

echo "⏳ Attente que les services soient prêts..."
sleep 5

# Lancer le backend
echo "🐍 Lancement du backend FastAPI..."
cd "$(dirname "$0")/.." || exit
source venv/bin/activate 2>/dev/null || true
uvicorn src.app:app --reload --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

# Lancer le frontend
echo "⚛️  Lancement du frontend React..."
cd frontend || exit
npm run dev &
FRONTEND_PID=$!

echo ""
echo "✅ Application lancée en mode développement!"
echo ""
echo "🌐 URLs:"
echo "   - Frontend: http://localhost:3000"
echo "   - Backend: http://localhost:8000"
echo "   - API Docs: http://localhost:8000/docs"
echo ""
echo "Pour arrêter: Ctrl+C"

# Attendre que l'utilisateur arrête
wait $BACKEND_PID $FRONTEND_PID
