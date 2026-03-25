from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from app.api.routes import documents, health, query
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.db.database import check_db_connection


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging()
    settings = get_settings()
    logger.info(f"Démarrage de doc-agent [{settings.app_env}]")
    await check_db_connection()
    yield
    logger.info("Arrêt de doc-agent")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title="Doc Agent API",
        description="IA agentique pour la compréhension et la gestion documentaire",
        version="0.1.0",
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if not settings.is_production else ["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router, prefix="/api/v1", tags=["health"])
    app.include_router(documents.router, prefix="/api/v1/documents", tags=["documents"])
    app.include_router(query.router, prefix="/api/v1/query", tags=["query"])

    return app


app = create_app()
