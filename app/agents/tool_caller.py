from __future__ import annotations

from typing import Any, Dict, List

from app.graph.state import GraphState
from app.tools.account_tools import reset_password
from app.tools.order_tools import get_refund_status, track_order


try:
    from langsmith.run_helpers import traceable  # type: ignore
except Exception:  # noqa: BLE001

    def traceable(*_args, **_kwargs):  # type: ignore
        def _wrap(fn):
            return fn

        return _wrap


def tool_caller(state: GraphState) -> Dict[str, Any]:
    """Call tools based on intent using Excel-backed mock data."""

    intent = (state.get("intent") or "other").strip().lower()
    entities = state.get("entities") or {}

    errors: List[Dict[str, Any]] = list(state.get("errors") or [])

    try:
        if intent == "order_tracking":
            order_id = str(entities.get("order_id", "")).strip()
            if not order_id:
                raise ValueError("order_id is required")
            tool_output = traceable(name="tool.track_order", metadata={"order_id": order_id})(track_order)(order_id)
            return {"tool_output": tool_output, "errors": errors}

        if intent == "refund":
            order_id = str(entities.get("order_id", "")).strip()
            if not order_id:
                raise ValueError("order_id is required")
            tool_output = traceable(name="tool.get_refund_status", metadata={"order_id": order_id})(get_refund_status)(
                order_id
            )
            return {"tool_output": tool_output, "errors": errors}

        if intent == "technical_issue":
            needs_reset = bool(entities.get("needs_password_reset"))
            if not needs_reset:
                return {"tool_output": {"ok": False, "data": None, "error": "NO_TOOL_NEEDED"}, "errors": errors}
            user_id = str(entities.get("user_id", "")).strip()
            if not user_id:
                raise ValueError("user_id is required")
            tool_output = traceable(name="tool.reset_password", metadata={"user_id": user_id})(reset_password)(user_id)
            return {"tool_output": tool_output, "errors": errors}

        return {"tool_output": {"ok": False, "data": None, "error": "NO_TOOL_FOR_INTENT"}, "errors": errors}
    except Exception as e:  # noqa: BLE001
        errors.append({"type": "TOOL_FAILURE", "message": str(e), "intent": intent})
        return {"tool_output": {"ok": False, "data": None, "error": "TOOL_FAILURE"}, "errors": errors}
