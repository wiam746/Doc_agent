"""
Interface Streamlit — prototype rapide pour tester le pipeline RAG.
Lancer avec : streamlit run ui/streamlit_app.py
"""

import httpx
import streamlit as st

API_BASE = "http://localhost:8000/api/v1"

st.set_page_config(
    page_title="Doc Agent",
    page_icon="📄",
    layout="wide",
)

st.title("📄 Doc Agent — Gestion documentaire IA")
st.caption("Propulsé par Anthropic Claude · LangGraph · ChromaDB · PostgreSQL")

# ── Sidebar : upload ───────────────────────────────────────────────────────────
with st.sidebar:
    st.header("📥 Importer un document")
    uploaded_file = st.file_uploader(
        "PDF, DOCX, XLSX, TXT",
        type=["pdf", "docx", "xlsx", "xls", "txt", "md"],
    )
    if uploaded_file and st.button("Ingérer", use_container_width=True):
        with st.spinner("Ingestion en cours…"):
            try:
                resp = httpx.post(
                    f"{API_BASE}/documents/upload",
                    files={"file": (uploaded_file.name, uploaded_file, uploaded_file.type)},
                    timeout=120.0,
                )
                data = resp.json()
                if resp.status_code == 200:
                    st.success(
                        f"✅ {data['chunks']} chunks indexés\n\n" f"Status : `{data['status']}`"
                    )
                else:
                    st.error(data.get("detail", "Erreur inconnue"))
            except Exception as e:
                st.error(f"Erreur : {e}")

    st.divider()
    st.header("📚 Documents indexés")
    if st.button("Rafraîchir", use_container_width=True):
        st.rerun()

    try:
        resp = httpx.get(f"{API_BASE}/documents/", timeout=10.0)
        docs = resp.json()
        if docs:
            for doc in docs:
                status_icon = "✅" if doc["status"] == "indexed" else "⏳"
                st.markdown(
                    f"{status_icon} **{doc['filename']}**  \n"
                    f"`{doc['chunks_count']} chunks` · {doc['file_type'].upper()}"
                )
        else:
            st.info("Aucun document indexé.")
    except Exception:
        st.warning("API non disponible")

# ── Zone principale : Q&A ──────────────────────────────────────────────────────
st.subheader("💬 Interroger les documents")

if "messages" not in st.session_state:
    st.session_state.messages = []

# Affiche l'historique
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("sources"):
            with st.expander("Sources utilisées"):
                for src in msg["sources"]:
                    st.markdown(f"- `{src}`")

# Input utilisateur
if question := st.chat_input("Posez votre question sur les documents…"):
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Recherche en cours…"):
            try:
                resp = httpx.post(
                    f"{API_BASE}/query/",
                    json={"question": question},
                    timeout=60.0,
                )
                data = resp.json()
                if resp.status_code == 200:
                    answer = data["answer"]
                    sources = data.get("sources", [])
                    st.markdown(answer)
                    if sources:
                        with st.expander(f"Sources ({len(sources)})"):
                            for src in sources:
                                st.markdown(f"- `{src}`")
                else:
                    answer = f"Erreur : {data.get('detail', 'Inconnue')}"
                    sources = []
                    st.error(answer)
            except Exception as e:
                answer = f"Erreur de connexion : {e}"
                sources = []
                st.error(answer)

    st.session_state.messages.append({"role": "assistant", "content": answer, "sources": sources})
