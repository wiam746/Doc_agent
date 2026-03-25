"""
Agent d'ingestion documentaire.
Orchestre : hash → chargement → chunking → embedding → stockage PG + Chroma.
"""

import uuid
from pathlib import Path

from loguru import logger
from sqlalchemy import select

from app.db.database import get_db_session
from app.db.models import Chunk, Document
from app.db.vector_store import get_vector_store
from app.loaders.document_loader import get_file_hash, load_document


async def ingest_document(file_path: Path) -> dict:
    """
    Ingère un document dans le système.
    Retourne un dict avec l'id du document et les stats d'ingestion.
    """
    # settings = get_settings()
    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {file_path}")

    file_hash = get_file_hash(file_path)
    file_size = file_path.stat().st_size

    async with get_db_session() as session:
        # Vérifie si le document existe déjà (déduplication)
        existing = await session.scalar(select(Document).where(Document.file_hash == file_hash))
        if existing:
            logger.info(f"Document déjà indexé : {file_path.name} (id={existing.id})")
            return {
                "document_id": str(existing.id),
                "status": "already_exists",
                "chunks": 0,
            }

        # Crée l'entrée document
        doc = Document(
            filename=file_path.name,
            file_type=file_path.suffix.lstrip(".").lower(),
            file_size=file_size,
            file_hash=file_hash,
            status="processing",
            metadata_={"original_path": str(file_path)},
        )
        session.add(doc)
        await session.flush()
        doc_id = str(doc.id)

    # Chargement et découpage (hors transaction pour éviter les timeouts)
    logger.info(f"Ingestion de {file_path.name} (id={doc_id})")
    chunks_data = load_document(file_path)

    if not chunks_data:
        async with get_db_session() as session:
            doc = await session.get(Document, uuid.UUID(doc_id))
            doc.status = "failed"
        return {"document_id": doc_id, "status": "failed", "chunks": 0}

    # Stockage vecteurs dans ChromaDB
    store = get_vector_store()
    chroma_ids = [f"{doc_id}_{i}" for i in range(len(chunks_data))]

    store.add_chunks(
        ids=chroma_ids,
        texts=[c["content"] for c in chunks_data],
        metadatas=[{**c["metadata"], "document_id": doc_id} for c in chunks_data],
    )

    # Stockage métadonnées chunks dans PostgreSQL
    async with get_db_session() as session:
        for i, (chunk_data, chroma_id) in enumerate(zip(chunks_data, chroma_ids, strict=False)):
            chunk = Chunk(
                document_id=uuid.UUID(doc_id),
                chroma_id=chroma_id,
                content=chunk_data["content"],
                chunk_index=i,
                metadata_=chunk_data["metadata"],
            )
            session.add(chunk)

        doc = await session.get(Document, uuid.UUID(doc_id))
        doc.status = "indexed"

    logger.info(
        f"Ingestion terminée : {file_path.name}",
        document_id=doc_id,
        chunks=len(chunks_data),
    )
    return {
        "document_id": doc_id,
        "status": "indexed",
        "chunks": len(chunks_data),
    }
