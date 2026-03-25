.PHONY: help install setup dev ui test lint format db-up db-down db-reset clean

PYTHON := python3.13
VENV   := venv
PIP    := $(VENV)/bin/pip
RUN    := $(VENV)/bin/python

help: ## Affiche cette aide
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | \
	awk 'BEGIN {FS = ":.*?## "}; {printf "  \033[36m%-18s\033[0m %s\n", $$1, $$2}'

# ── Installation ───────────────────────────────────────────────────────────────

install: ## Crée le venv et installe les dépendances
	$(PYTHON) -m venv $(VENV)
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@echo "✅ Venv prêt. Active-le avec : source venv/bin/activate"

setup: install ## Installation complète (venv + pre-commit + dossiers)
	$(VENV)/bin/pre-commit install
	mkdir -p data/uploads data/processed logs
	cp -n .env.example .env || true
	@echo "✅ Projet initialisé. Édite .env avec ta clé Anthropic."

# ── Lancement ──────────────────────────────────────────────────────────────────

dev: ## Lance l'API FastAPI en mode développement (hot-reload)
	$(VENV)/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

ui: ## Lance l'interface Streamlit
	$(VENV)/bin/streamlit run ui/streamlit_app.py --server.port 8501

# ── Bases de données ───────────────────────────────────────────────────────────

db-up: ## Démarre PostgreSQL et ChromaDB via Docker Compose
	docker compose up -d
	@echo "⏳ Attente de PostgreSQL..."
	@sleep 3
	@docker compose ps

db-down: ## Arrête les conteneurs
	docker compose down

db-reset: ## Supprime et recrée les volumes (ATTENTION : perte de données)
	docker compose down -v
	docker compose up -d

# ── Qualité ────────────────────────────────────────────────────────────────────

test: ## Lance les tests avec couverture
	$(VENV)/bin/pytest

test-unit: ## Lance uniquement les tests unitaires
	$(VENV)/bin/pytest tests/unit/ -v

test-integration: ## Lance uniquement les tests d'intégration
	$(VENV)/bin/pytest tests/integration/ -v

lint: ## Vérifie le code avec Ruff
	$(VENV)/bin/ruff check app/ tests/

format: ## Formate le code (Ruff + Black)
	$(VENV)/bin/ruff check --fix app/ tests/
	$(VENV)/bin/black app/ tests/ ui/

# ── Utilitaires ────────────────────────────────────────────────────────────────

clean: ## Supprime les fichiers temporaires
	find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	rm -rf htmlcov .coverage .pytest_cache

logs: ## Affiche les logs en temps réel
	tail -f logs/doc_agent_*.log

status: ## Vérifie l'état de l'API et des services
	@echo "── API FastAPI ──"
	@curl -s http://localhost:8000/api/v1/health | python3 -m json.tool || echo "API non disponible"
	@echo "\n── Docker ──"
	@docker compose ps
