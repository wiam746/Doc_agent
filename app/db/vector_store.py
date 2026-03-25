from functools import lru_cache
from typing import Any

import chromadb
from loguru import logger
from sentence_transformers import SentenceTransformer

from app.core.config import get_settings


class VectorStore:
    """Wrapper ChromaDB avec embeddings sentence-transformers locaux."""

    def __init__(self) -> None:
        settings = get_settings()
        self._client = chromadb.HttpClient(
            host=settings.chroma_host,
            port=settings.chroma_port,
        )
        self._embedder = SentenceTransformer(
            settings.embedding_model,
            device=settings.embedding_device,
        )
        self._collection_name = settings.chroma_collection
        self._collection = self._get_or_create_collection()
        logger.info(
            "VectorStore initialisé",
            collection=self._collection_name,
            model=settings.embedding_model,
        )

    def _get_or_create_collection(self):
        return self._client.get_or_create_collection(
            name=self._collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def embed(self, texts: list[str]) -> list[list[float]]:
        return self._embedder.encode(texts, show_progress_bar=False).tolist()

    def add_chunks(
        self,
        ids: list[str],
        texts: list[str],
        metadatas: list[dict[str, Any]],
    ) -> None:
        embeddings = self.embed(texts)
        self._collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=texts,
            metadatas=metadatas,
        )
        logger.debug(f"Ajout de {len(ids)} chunks dans ChromaDB")

    def query(
        self,
        query_text: str,
        n_results: int | None = None,
        where: dict | None = None,
    ) -> list[dict[str, Any]]:
        settings = get_settings()
        k = n_results or settings.top_k_results
        embedding = self.embed([query_text])[0]

        results = self._collection.query(
            query_embeddings=[embedding],
            n_results=k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )

        output = []
        for i in range(len(results["ids"][0])):
            output.append(
                {
                    "id": results["ids"][0][i],
                    "content": results["documents"][0][i],
                    "metadata": results["metadatas"][0][i],
                    "score": 1.0 - results["distances"][0][i],  # cosine → similarité
                }
            )
        return output

    def delete_by_document(self, document_id: str) -> None:
        results = self._collection.get(where={"document_id": document_id}, include=[])
        if results["ids"]:
            self._collection.delete(ids=results["ids"])
            logger.info(f"Suppression de {len(results['ids'])} chunks pour document {document_id}")

    def count(self) -> int:
        return self._collection.count()


@lru_cache
def get_vector_store() -> VectorStore:
    return VectorStore()
