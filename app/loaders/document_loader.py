import hashlib
from pathlib import Path
from typing import Any

from langchain_community.document_loaders import (
    PyMuPDFLoader,
    TextLoader,
    UnstructuredExcelLoader,
    UnstructuredWordDocumentLoader,
)
from langchain_text_splitters import RecursiveCharacterTextSplitter
from loguru import logger

from app.core.config import get_settings

SUPPORTED_EXTENSIONS = {
    ".pdf": PyMuPDFLoader,
    ".docx": UnstructuredWordDocumentLoader,
    ".doc": UnstructuredWordDocumentLoader,
    ".xlsx": UnstructuredExcelLoader,
    ".xls": UnstructuredExcelLoader,
    ".txt": TextLoader,
    ".md": TextLoader,
}


def get_file_hash(file_path: Path) -> str:
    """SHA-256 du fichier pour détecter les doublons."""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()


def load_document(file_path: Path) -> list[dict[str, Any]]:
    """
    Charge un document et retourne une liste de chunks avec métadonnées.
    Retourne [] si le format n'est pas supporté.
    """
    settings = get_settings()
    suffix = file_path.suffix.lower()

    loader_class = SUPPORTED_EXTENSIONS.get(suffix)
    if loader_class is None:
        logger.warning(f"Format non supporté : {suffix}")
        return []

    logger.info(f"Chargement du document : {file_path.name}")
    loader = loader_class(str(file_path))
    raw_docs = loader.load()

    if not raw_docs:
        logger.warning(f"Document vide : {file_path.name}")
        return []

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )

    split_docs = splitter.split_documents(raw_docs)
    logger.info(f"Document découpé en {len(split_docs)} chunks")

    chunks = []
    for i, doc in enumerate(split_docs):
        chunks.append(
            {
                "content": doc.page_content.strip(),
                "chunk_index": i,
                "metadata": {
                    "source": file_path.name,
                    "file_type": suffix.lstrip("."),
                    "page": doc.metadata.get("page", 0),
                    **doc.metadata,
                },
            }
        )

    return [c for c in chunks if c["content"]]  # filtre les chunks vides
