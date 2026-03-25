#!/usr/bin/env bash
# scripts/start.sh — Démarre tous les services du projet
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

echo "🚀 Démarrage de doc-agent"
echo "────────────────────────────────────"

# Vérifie que .env existe
if [ ! -f ".env" ]; then
    echo "⚠️  Fichier .env manquant. Copie depuis .env.example..."
    cp .env.example .env
    echo "❗ Édite .env avec ta clé ANTHROPIC_API_KEY avant de continuer."
    exit 1
fi

# Vérifie que le venv existe
if [ ! -d "venv" ]; then
    echo "⚠️  Venv non trouvé. Lance d'abord : make setup"
    exit 1
fi

# Crée les dossiers de données
mkdir -p data/uploads data/processed logs

# Démarre les bases de données
echo "📦 Démarrage PostgreSQL + ChromaDB..."
docker compose up -d
sleep 3

# Vérifie la santé des conteneurs
if ! docker compose ps | grep -q "healthy\|running"; then
    echo "❌ Erreur de démarrage des conteneurs Docker"
    docker compose logs
    exit 1
fi

echo "✅ PostgreSQL et ChromaDB démarrés"
echo ""
echo "▶  API FastAPI  → http://localhost:8000"
echo "▶  Docs Swagger → http://localhost:8000/docs"
echo "▶  UI Streamlit → http://localhost:8501 (lance avec : make ui)"
echo ""
echo "📌 Pour lancer l'API :"
echo "   source venv/bin/activate && uvicorn app.main:app --reload"
