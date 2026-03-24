from __future__ import annotations

from app.graph.state import GraphState


def route_next_node(state: GraphState) -> str:
    """Route execution after intent classification.

    Rules:
    - FAQ always uses RAG.
    - Tool-based intents call tools only when required identifiers are present.
    - Otherwise generate a response asking for missing info.
    """

    intent = (state.get("intent") or "other").strip().lower()
    entities = state.get("entities") or {}

    if intent == "faq":
        return "rag_retriever"

    if intent in {"order_tracking", "refund"}:
        return "tool_caller" if entities.get("order_id") else "response_generator"

    if intent == "technical_issue":
        needs_reset = bool(entities.get("needs_password_reset"))
        return "tool_caller" if needs_reset and entities.get("user_id") else "response_generator"

    return "response_generator"
