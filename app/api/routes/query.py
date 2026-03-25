from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.agents.rag_agent import ask

router = APIRouter()


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=2000)
    document_id: str | None = None  # filtrer sur un doc précis (futur)


class QueryResponse(BaseModel):
    answer: str
    sources: list[str]
    chunks_used: int


@router.post("/", response_model=QueryResponse)
async def query_documents(body: QueryRequest):
    """Interroge les documents via l'agent RAG."""
    if not body.question.strip():
        raise HTTPException(status_code=422, detail="La question ne peut pas être vide.")

    try:
        result = await ask(body.question)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erreur agent : {str(e)}") from e

    return QueryResponse(
        answer=result["answer"],
        sources=result["sources"],
        chunks_used=result["chunks_used"],
    )
