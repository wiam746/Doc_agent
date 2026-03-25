from fastapi import APIRouter
from pydantic import BaseModel

from app.core.config import get_settings
from app.db.database import check_db_connection

router = APIRouter()


class HealthResponse(BaseModel):
    status: str
    env: str
    db: str
    version: str = "0.1.0"


@router.get("/health", response_model=HealthResponse)
async def health_check():
    db_ok = await check_db_connection()
    return HealthResponse(
        status="ok",
        env=get_settings().app_env,
        db="ok" if db_ok else "error",
    )
