# 📄 Doc Agent — IA Agentique pour la Gestion Documentaire

Agent IA basé sur **Anthropic Claude**, **LangGraph** et **RAG** pour comprendre, interroger et gérer des documents (PDF, DOCX, XLSX, TXT).

## Stack technique

| Couche | Technologie | Rôle |
|---|---|---|
| LLM | Anthropic Claude 3.5 Sonnet / Haiku | Raisonnement, génération de réponses |
| Agent | LangGraph + LangChain | Orchestration agents, RAG pipeline |
| API | FastAPI + Uvicorn | REST API asynchrone |
| UI | Streamlit | Interface prototype |
| DB relationnelle | PostgreSQL 16 | Métadonnées, historique, tâches |
| DB vectorielle | ChromaDB | Vecteurs pour la recherche sémantique |
| Embeddings | sentence-transformers (all-MiniLM-L6-v2) | Embeddings locaux (~90 Mo) |
| Parsing docs | Unstructured.io + PyMuPDF | PDF, DOCX, XLSX, TXT |
| Config | python-dotenv + pydantic-settings | Variables d'environnement typées |
| Logs | Loguru | Logs structurés + rotation |
| Tests | pytest + pytest-asyncio | Tests unitaires et d'intégration |
| Qualité | Ruff + Black + pre-commit | Lint, formatage, hooks git |
| Infra locale | Docker Compose | PostgreSQL + ChromaDB isolés |

---

## Prérequis

- Debian 13 / Linux
- Python 3.13+
- Docker + Docker Compose
- Clé API Anthropic ([console.anthropic.com](https://console.anthropic.com))
- ~3 Go d'espace disque (modèles + dépendances)

---

## Installation rapide

```bash
# 1. Clone et entre dans le projet
git clone <repo> doc_agent && cd doc_agent

# 2. Initialisation complète (venv + pre-commit + dossiers)
make setup

# 3. Configure ta clé API
nano .env   # ANTHROPIC_API_KEY=sk-ant-xxxx

# 4. Démarre les bases de données
make db-up

# 5. Active le venv et lance l'API
source venv/bin/activate
make dev
```

L'API est disponible sur `http://localhost:8000`
La doc Swagger sur `http://localhost:8000/docs`

---

## Utilisation

### Interface Streamlit (recommandée pour tester)

```bash
# Dans un second terminal
source venv/bin/activate
make ui
# → http://localhost:8501
```

### API REST directe

**Upload d'un document :**
```bash
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@mon_rapport.pdf"
```

**Interroger les documents :**
```bash
curl -X POST http://localhost:8000/api/v1/query/ \
  -H "Content-Type: application/json" \
  -d '{"question": "Quelles sont les conclusions principales du rapport ?"}'
```

**Lister les documents :**
```bash
curl http://localhost:8000/api/v1/documents/
```

---

## Structure du projet

```
doc_agent/
├── app/
│   ├── agents/
│   │   ├── ingestion_agent.py   # Pipeline d'ingestion documentaire
│   │   └── rag_agent.py         # Agent RAG (LangGraph)
│   ├── api/
│   │   └── routes/
│   │       ├── documents.py     # Upload, liste, suppression
│   │       ├── health.py        # Health check
│   │       └── query.py         # Interrogation RAG
│   ├── core/
│   │   ├── config.py            # Pydantic settings
│   │   └── logging.py           # Loguru setup
│   ├── db/
│   │   ├── database.py          # SQLAlchemy async engine
│   │   ├── models.py            # ORM models (Document, Chunk, Message…)
│   │   └── vector_store.py      # ChromaDB wrapper
│   ├── loaders/
│   │   └── document_loader.py   # Unstructured + LangChain loaders
│   └── main.py                  # FastAPI app factory
├── ui/
│   └── streamlit_app.py         # Interface prototype
├── tests/
│   ├── unit/                    # Tests unitaires
│   └── integration/             # Tests API
├── migrations/                  # Alembic
├── docker/
│   └── postgres/init.sql        # Initialisation BDD
├── scripts/
│   └── start.sh                 # Script de démarrage
├── docker-compose.yml
├── requirements.txt
├── pyproject.toml               # Ruff + Black config
├── pytest.ini
├── Makefile
└── .env.example
```

---

## Commandes Makefile

```bash
make help           # Affiche toutes les commandes
make setup          # Installation complète
make dev            # Lance l'API (hot-reload)
make ui             # Lance Streamlit
make db-up          # Démarre PostgreSQL + ChromaDB
make db-down        # Arrête les conteneurs
make test           # Lance tous les tests + couverture
make lint           # Vérifie le code
make format         # Formate le code
make clean          # Supprime les fichiers temporaires
```

---

## Architecture RAG

```
Document uploadé
      │
      ▼
[Ingestion Agent]
  ├── Hash SHA-256 (déduplication)
  ├── Unstructured.io (parsing)
  ├── RecursiveTextSplitter (chunking 512 tokens)
  ├── sentence-transformers (embedding local)
  ├── ChromaDB (stockage vecteurs)
  └── PostgreSQL (métadonnées + chunks)

Question utilisateur
      │
      ▼
[RAG Agent — LangGraph]
  ├── retrieve  → ChromaDB similarity search
  ├── grade     → Claude Haiku filtre les chunks hors-sujet
  └── generate  → Claude Sonnet génère la réponse finale
```

---

## Optimisation RAM (8 Go)

- **Modèle embedding** : `all-MiniLM-L6-v2` (~90 Mo) — léger et performant
- **ChromaDB + PostgreSQL** dans Docker : ~400 Mo au total
- **FastAPI** async : pas de threads bloquants
- **Chunking** : 512 tokens par chunk, batch processing
- Évite `torch` GPU inutilement (force `device=cpu`)

---

## Développement

### Ajouter un nouveau loader

```python
# app/loaders/document_loader.py
from langchain_community.document_loaders import MonNouveauLoader

SUPPORTED_EXTENSIONS = {
    ...
    ".mon_ext": MonNouveauLoader,
}
```

### Ajouter un outil à l'agent

```python
# app/tools/mon_outil.py
from langchain_core.tools import tool

@tool
def mon_outil(param: str) -> str:
    """Description de l'outil pour le LLM."""
    return f"Résultat : {param}"
```

### Migration base de données

```bash
source venv/bin/activate
alembic revision --autogenerate -m "description"
alembic upgrade head
```

---

## Licence

MIT — Projet personnel / usage libre.
