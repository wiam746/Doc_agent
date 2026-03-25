import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from loguru import logger
from pydantic import BaseModel
from sqlalchemy import select

from app.agents.ingestion_agent import ingest_document
from app.core.config import get_settings
from app.db.database import get_db_session
from app.db.models import Document

router = APIRouter()


class DocumentResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    status: str
    chunks_count: int = 0


class IngestResponse(BaseModel):
    document_id: str
    status: str
    chunks: int
    message: str


@router.post("/upload", response_model=IngestResponse)
async def upload_document(file: UploadFile = File(...)):
    """Upload et ingestion d'un document."""
    settings = get_settings()
    allowed = {".pdf", ".docx", ".doc", ".xlsx", ".xls", ".txt", ".md"}
    suffix = Path(file.filename).suffix.lower()

    if suffix not in allowed:
        raise HTTPException(
            status_code=415,
            detail=f"Format non supporté : {suffix}. Formats acceptés : {', '.join(allowed)}",
        )

    # Sauvegarde temporaire
    dest = settings.upload_dir / file.filename
    with open(dest, "wb") as f:
        shutil.copyfileobj(file.file, f)

    logger.info(f"Fichier reçu : {file.filename} ({file.size} bytes)")

    try:
        result = await ingest_document(dest)
    except Exception as e:
        dest.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=str(e)) from e

    return IngestResponse(
        document_id=result["document_id"],
        status=result["status"],
        chunks=result["chunks"],
        message=f"Document '{file.filename}' ingéré avec succès.",
    )


@router.get("/", response_model=list[DocumentResponse])
async def list_documents(limit: int = 20, offset: int = 0):
    """Liste les documents indexés."""
    async with get_db_session() as session:
        docs = await session.scalars(
            select(Document).order_by(Document.created_at.desc()).limit(limit).offset(offset)
        )
        result = []
        for doc in docs:
            chunks_count = len(doc.chunks) if doc.chunks else 0
            result.append(
                DocumentResponse(
                    id=str(doc.id),
                    filename=doc.filename,
                    file_type=doc.file_type,
                    status=doc.status,
                    chunks_count=chunks_count,
                )
            )
    return result


@router.delete("/{document_id}", status_code=204)
async def delete_document(document_id: str):
    """Supprime un document et ses vecteurs."""
    from app.db.vector_store import get_vector_store

    async with get_db_session() as session:
        doc = await session.get(Document, uuid.UUID(document_id))
        if not doc:
            raise HTTPException(status_code=404, detail="Document introuvable")
        await session.delete(doc)

    # Suppression vecteurs
    store = get_vector_store()
    store.delete_by_document(document_id)
    logger.info(f"Document supprimé : {document_id}")
