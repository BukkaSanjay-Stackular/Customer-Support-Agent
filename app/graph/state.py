from __future__ import annotations

from typing import Any, Dict, List, Optional, TypedDict


class GraphState(TypedDict, total=False):
    """Shared mutable state passed between LangGraph nodes.

    This keeps compatibility with the original AGENTS.md while adding minimal
    production-ready fields needed for sessioning, RAG index selection, and
    structured error capture.
    """

    # Core fields (from AGENTS.md)
    user_query: str
    intent: str
    retrieved_docs: List[Dict[str, Any]]
    tool_output: Dict[str, Any]
    response: str
    memory: List[Dict[str, Any]]
    confidence: float
    escalate: bool

    # Additions
    conversation_id: Optional[str]
    rag_index: Optional[str]
    entities: Dict[str, Any]
    errors: List[Dict[str, Any]]

    # Observability / ops
    trace_id: Optional[str]
    handoff_note: Optional[str]
