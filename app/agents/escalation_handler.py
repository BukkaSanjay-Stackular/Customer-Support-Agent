from __future__ import annotations

import json
from typing import Any, Dict, List

from app.core.settings import get_settings
from app.graph.state import GraphState


def escalation_handler(state: GraphState) -> Dict[str, Any]:
    """Decide whether the conversation should be escalated to a human agent."""

    settings = get_settings()
    confidence = float(state.get("confidence") or 0.0)

    errors: List[Dict[str, Any]] = list(state.get("errors") or [])
    tool_output = state.get("tool_output") or {}

    escalate = False

    if confidence < settings.confidence_escalation_threshold:
        escalate = True

    # Escalate on explicit tool signals
    if tool_output.get("error") in {"RESET_NOT_ALLOWED", "TOOL_FAILURE"}:
        escalate = True

    # Escalate on repeated/critical errors
    if any(e.get("type") in {"TOOL_FAILURE", "LLM_NOT_CONFIGURED"} for e in errors):
        escalate = True

    # If the LLM failed during generation, escalate after a couple of failures.
    llm_failures = [e for e in errors if e.get("type") in {"LLM_FAILURE"}]
    if len(llm_failures) >= 2:
        escalate = True

    handoff_note: str | None = None
    if escalate:
        payload = {
            "conversation_id": state.get("conversation_id"),
            "intent": state.get("intent"),
            "confidence": confidence,
            "entities": state.get("entities") or {},
            "tool_output": tool_output or {},
            "errors": errors[-5:],
            "last_user_message": state.get("user_query"),
            "last_assistant_message": state.get("response"),
        }
        handoff_note = (
            "HUMAN HANDOFF NOTE\n"
            "- Summary: User needs help with support request\n"
            "- Context (JSON): "
            + json.dumps(payload, ensure_ascii=False)
        )

    return {"escalate": escalate, "handoff_note": handoff_note}
