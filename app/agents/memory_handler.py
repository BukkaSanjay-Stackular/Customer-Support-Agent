from __future__ import annotations

import uuid
from typing import Any, Dict
from app.graph.state import GraphState
from app.services.memory_service import get_memory_repo


def memory_handler(state: GraphState) -> Dict[str, Any]:
    """Persist the turn and load recent memory."""

    repo = get_memory_repo()

    conversation_id = state.get("conversation_id") or str(uuid.uuid4())
    user_query = (state.get("user_query") or "").strip()
    response = (state.get("response") or "").strip()

    repo.ensure_conversation(conversation_id)
    if user_query:
        repo.add_message(conversation_id, "user", user_query)
    if response:
        repo.add_message(conversation_id, "assistant", response)

    memory = repo.get_recent_messages(conversation_id, limit=20)
    return {"conversation_id": conversation_id, "memory": memory}
