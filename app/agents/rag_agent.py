"""
Agent RAG principal — LangGraph + Anthropic Claude.

Workflow :
  1. retrieve  → recherche les chunks pertinents dans ChromaDB
  2. grade      → filtre les chunks vraiment utiles (optionnel, modèle rapide)
  3. generate   → génère la réponse finale avec le contexte retenu
"""

from typing import TypedDict

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from loguru import logger

from app.core.config import get_settings
from app.db.vector_store import get_vector_store

# ── État du graphe ─────────────────────────────────────────────────────────────


class AgentState(TypedDict):
    question: str
    retrieved_chunks: list[dict]
    filtered_chunks: list[dict]
    answer: str
    sources: list[str]


# ── Nœuds du graphe ────────────────────────────────────────────────────────────


def node_retrieve(state: AgentState) -> AgentState:
    """Récupère les chunks les plus proches sémantiquement."""
    store = get_vector_store()
    chunks = store.query(state["question"])
    logger.debug(f"Retrieve : {len(chunks)} chunks trouvés")
    return {**state, "retrieved_chunks": chunks}


def node_grade(state: AgentState) -> AgentState:
    """
    Filtre les chunks peu pertinents avec le modèle rapide.
    Évite d'envoyer du contexte hors-sujet au modèle principal.
    """
    settings = get_settings()
    if not state["retrieved_chunks"]:
        return {**state, "filtered_chunks": []}

    llm = ChatAnthropic(
        model=settings.llm_model_fast,
        max_tokens=8,
        temperature=0.0,
        api_key=settings.anthropic_api_key,
    )

    filtered = []
    for chunk in state["retrieved_chunks"]:
        prompt = (
            f"Question : {state['question']}\n\n"
            f"Passage : {chunk['content'][:400]}\n\n"
            "Ce passage est-il utile pour répondre à la question ? "
            "Réponds uniquement par 'oui' ou 'non'."
        )
        try:
            result = llm.invoke([HumanMessage(content=prompt)])
            if "oui" in result.content.lower():
                filtered.append(chunk)
        except Exception as e:
            logger.warning(f"Erreur grading chunk : {e}")
            filtered.append(chunk)  # garde en cas d'erreur

    logger.debug(f"Grade : {len(filtered)}/{len(state['retrieved_chunks'])} chunks retenus")
    return {**state, "filtered_chunks": filtered}


def node_generate(state: AgentState) -> AgentState:
    """Génère la réponse finale avec le contexte filtré."""
    settings = get_settings()
    chunks = state["filtered_chunks"] or state["retrieved_chunks"]

    if not chunks:
        return {
            **state,
            "answer": "Je n'ai pas trouvé d'information pertinente dans les documents disponibles.",
            "sources": [],
        }

    context = "\n\n---\n\n".join(
        f"[Source : {c['metadata'].get('source', 'inconnu')}]\n{c['content']}" for c in chunks
    )

    system_prompt = (
        "Tu es un assistant expert en analyse documentaire. "
        "Réponds à la question en te basant UNIQUEMENT sur le contexte fourni. "
        "Si le contexte ne contient pas la réponse, dis-le clairement. "
        "Cite les sources entre crochets quand tu utilises une information."
    )

    llm = ChatAnthropic(
        model=settings.llm_model,
        max_tokens=settings.llm_max_tokens,
        temperature=settings.llm_temperature,
        api_key=settings.anthropic_api_key,
    )

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"Contexte :\n{context}\n\nQuestion : {state['question']}"),
    ]

    response = llm.invoke(messages)
    sources = list({c["metadata"].get("source", "inconnu") for c in chunks})

    logger.info(f"Réponse générée ({len(response.content)} caractères), sources : {sources}")
    return {**state, "answer": response.content, "sources": sources}


# ── Construction du graphe ─────────────────────────────────────────────────────


def build_rag_agent() -> StateGraph:
    graph = StateGraph(AgentState)
    graph.add_node("retrieve", node_retrieve)
    graph.add_node("grade", node_grade)
    graph.add_node("generate", node_generate)

    graph.add_edge(START, "retrieve")
    graph.add_edge("retrieve", "grade")
    graph.add_edge("grade", "generate")
    graph.add_edge("generate", END)

    return graph.compile()


# Singleton compilé
_rag_agent = None


def get_rag_agent():
    global _rag_agent
    if _rag_agent is None:
        _rag_agent = build_rag_agent()
        logger.info("Agent RAG compilé")
    return _rag_agent


async def ask(question: str) -> dict:
    """Point d'entrée principal pour interroger les documents."""
    agent = get_rag_agent()
    initial_state = AgentState(
        question=question,
        retrieved_chunks=[],
        filtered_chunks=[],
        answer="",
        sources=[],
    )
    result = await agent.ainvoke(initial_state)
    return {
        "answer": result["answer"],
        "sources": result["sources"],
        "chunks_used": len(result["filtered_chunks"]),
    }
