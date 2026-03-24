from __future__ import annotations

from typing import Any, Dict, List

from app.core.settings import get_settings
from app.graph.state import GraphState
from app.rag.vectorstore import load_index


def rag_retriever(state: GraphState) -> Dict[str, Any]:
    """Retrieve relevant documents from the selected FAISS index."""

    settings = get_settings()
    user_query = (state.get("user_query") or "").strip()
    index_name = (state.get("rag_index") or "faq").strip().lower()

    errors: List[Dict[str, Any]] = list(state.get("errors") or [])

    vs = load_index(index_name, settings=settings)
    if vs is None:
        errors.append({"type": "RAG_INDEX_MISSING", "index": index_name})
        return {"retrieved_docs": [], "errors": errors}

    try:
        results = vs.similarity_search_with_score(user_query, k=settings.rag_top_k)
        retrieved_docs = [
            {
                "page_content": doc.page_content,
                "metadata": doc.metadata,
                "score": float(score) if score is not None else None,
            }
            for doc, score in results
        ]
        return {"retrieved_docs": retrieved_docs, "errors": errors}
    except Exception as e:  # noqa: BLE001
        errors.append({"type": "RAG_FAILURE", "message": str(e), "index": index_name})
        return {"retrieved_docs": [], "errors": errors}
