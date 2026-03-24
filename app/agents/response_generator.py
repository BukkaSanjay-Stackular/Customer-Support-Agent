from __future__ import annotations

import json
import logging
from typing import Any, Dict, List, Tuple

from langchain_core.messages import HumanMessage, SystemMessage

from app.core.settings import get_settings
from app.graph.state import GraphState
from app.services.llm import get_llm, llm_diagnostics


logger = logging.getLogger(__name__)


def _missing_id_prompt(intent: str, entities: Dict[str, Any]) -> str | None:
    if intent in {"order_tracking", "refund"} and not entities.get("order_id"):
        return (
            "Got it — I can help.\n\n"
            "To look this up, please share your order ID (for example, ORD-10001)."
        )
    if intent == "technical_issue" and entities.get("needs_password_reset") and not entities.get("user_id"):
        return (
            "No worries — I can help with that.\n\n"
            "Please share your user ID (for example, USR-0001) so I can check reset eligibility."
        )
    return None


def _format_tool_result(intent: str, tool_output: Dict[str, Any], user_query: str | None = None) -> str:
    if not tool_output:
        return "Hmm — I couldn’t access the lookup results right now. Can you try again in a moment?"

    ok = bool(tool_output.get("ok"))
    err = tool_output.get("error")
    data = tool_output.get("data") or {}

    if not ok:
        if err == "NOT_FOUND":
            return (
                "Thanks — I checked, but I couldn’t find a matching record for that ID.\n\n"
                "Could you double-check the ID and resend it? (It should look like ORD-12345 or USR-0001.)"
            )
        if err == "RESET_NOT_ALLOWED":
            return "It looks like password reset is blocked for this account. The safest next step is a quick handoff to a human agent for verification."
        if err == "NO_TOOL_NEEDED":
            return "Got it — I can help troubleshoot. What error message are you seeing, and what have you tried so far?"
        return "Something went wrong while checking that. Can you try again, or tell me a bit more about what you’re seeing?"

    if intent == "order_tracking":
        q = (user_query or "").lower()
        status = str(data.get("status") or "").strip().lower()

        # Address change guidance
        if any(k in q for k in ["change address", "change the address", "update address", "delivery address"]):
            if status == "processing":
                return (
                    "Got it — we can usually change the delivery address while an order is still processing.\n\n"
                    "Please send the *new full address* (name, street, city, postal code, country) and confirm this is the correct order."
                )
            if status in {"shipped", "delivered", "delayed"}:
                return (
                    "I found your order, but it’s already shipped — address changes are usually handled by the carrier at this stage.\n\n"
                    "Next steps:\n"
                    "1) Contact the carrier and request an address change / hold-for-pickup (if supported).\n"
                    "2) If the carrier can’t change it, we can help after delivery with a return/refund if needed.\n\n"
                    "If you want, paste the city + postal code you need it delivered to and I’ll tell you the safest option."
                )

        # Cancellation guidance
        if any(k in q for k in ["cancel", "cancellation", "cancel my order"]) and status:
            if status in {"processing"}:
                return (
                    "Thanks — I found your order and it’s still processing.\n\n"
                    "Cancellation is usually possible at this stage. Please confirm: do you want to cancel the full order?"
                )
            if status in {"shipped", "delivered"}:
                return (
                    f"I found your order, but it’s already **{status}**, so cancellation may not be possible.\n\n"
                    "Next best option is typically a return/refund after delivery (or a delivery intercept if the carrier allows it).\n\n"
                    "Do you want help with a return/refund instead?"
                )

        # Late/no updates guidance
        if any(k in q for k in ["late", "delayed", "no update", "no updates", "stuck", "not moving"]):
            return (
                "Thanks — I pulled up your order.\n\n"
                f"Status: {data.get('status')}\n"
                f"Carrier: {data.get('carrier')}\n"
                f"Tracking number: {data.get('tracking_number') or '—'}\n"
                f"Last update: {data.get('last_update_iso') or '—'}\n\n"
                "If there are no tracking updates for 48+ hours, the next step is usually a carrier inquiry.\n"
                "Do you want to treat this as (1) delayed delivery or (2) delivered-but-missing?"
            )

        return (
            "Thanks — I found your order. Here are the latest details:\n\n"
            f"Status: {data.get('status')}\n"
            f"Carrier: {data.get('carrier')}\n"
            f"Tracking number: {data.get('tracking_number') or '—'}\n"
            f"Last update: {data.get('last_update_iso') or '—'}\n"
            f"ETA: {data.get('eta_iso') or '—'}\n\n"
            "If you tell me what’s wrong (late delivery, no tracking updates, wrong item, etc.), I’ll guide you on the next step."
        )

    if intent == "refund":
        return (
            "Thanks — here’s what I see for your refund:\n\n"
            f"Status: {data.get('refund_status')}\n"
            f"Amount: {data.get('refund_amount')} {data.get('currency')}\n"
            f"Method: {data.get('refund_method')}\n"
            f"Last updated: {data.get('updated_at_iso')}\n\n"
            "If you tell me your goal (cancel, return, refund ETA), I’ll walk you through it."
        )

    if intent == "technical_issue":
        return (
            "Got it — here’s what I see for password reset eligibility:\n\n"
            f"Allowed: {bool(data.get('can_reset_password'))}\n"
            f"Email: {data.get('email')}\n\n"
            "Do you want to reset the password, or are you seeing a specific login error?"
        )

    return "Tool request completed."


def _fallback_response(state: GraphState) -> Tuple[str, float]:
    intent = (state.get("intent") or "other").strip().lower()
    entities = state.get("entities") or {}

    missing = _missing_id_prompt(intent, entities)
    if missing:
        return missing, min(float(state.get("confidence") or 0.5), 0.6)

    if intent == "faq":
        docs = state.get("retrieved_docs") or []
        if not docs:
            return (
                "Happy to help. Quick question so I can point you the right way:\n\n"
                "Is this about (1) an order, (2) a refund/return, or (3) your account/login?",
                0.6,
            )
        snippet = (docs[0].get("page_content") or "").strip()
        return f"Here’s what I found:\n\n{snippet}\n\nIf you want, tell me your situation and I’ll tailor it.", float(state.get("confidence") or 0.7)

    if intent in {"order_tracking", "refund", "technical_issue"}:
        return (
            _format_tool_result(intent, state.get("tool_output") or {}, user_query=str(state.get("user_query") or "")),
            float(state.get("confidence") or 0.7),
        )

    return (
        "Hey! How can I help today — order, refund/return, or account/login?",
        0.5,
    )


def response_generator(state: GraphState) -> Dict[str, Any]:
    """Generate final response text.

    Uses Gemini when configured; otherwise uses Ollama when configured.
    If neither is configured, returns an actionable configuration message.
    """

    settings = get_settings()
    intent = (state.get("intent") or "other").strip().lower()
    user_query = str(state.get("user_query") or "").strip()

    # If we already have tool output, prefer a fast grounded response.
    if intent in {"order_tracking", "refund", "technical_issue"} and state.get("tool_output"):
        text = _format_tool_result(intent, state.get("tool_output") or {}, user_query=user_query)
        return {"response": text, "confidence": float(state.get("confidence") or 0.75)}

    # Small talk: respond briefly and steer back to support.
    q = user_query.lower()
    if intent == "other" and any(k in q for k in ["how are you", "how is your day", "how's your day"]):
        return {
            "response": "Doing well — thanks for asking. What can I help you with today (order, refund/return, or account)?",
            "confidence": 0.7,
        }

    # If we need an identifier, ask immediately.
    missing = _missing_id_prompt(intent, state.get("entities") or {})
    if missing:
        return {"response": missing, "confidence": min(float(state.get("confidence") or 0.5), 0.6)}

    try:
        llm = get_llm(settings)

        diag = llm_diagnostics(settings)
        logger.info("llm selected", extra=diag)

        retrieved_docs = state.get("retrieved_docs") or []
        tool_output = state.get("tool_output") or {}
        memory = state.get("memory") or []

        system = SystemMessage(
            content=(
                "You are a senior customer support agent for an ecommerce company. "
                "Tone: friendly, calm, and professional. "
                "Style: guide the user step-by-step, confirm what you understood, and ask 1 concise clarifying question if needed. "
                "Grounding rules: do NOT invent facts; rely only on tool_output and retrieved_docs. "
                "If a tool says NOT_FOUND or TOOL_FAILURE, explain it politely and tell the user exactly what to send next. "
                "Keep replies short, but not cold."
            )
        )

        context = {
            "intent": intent,
            "retrieved_docs": retrieved_docs,
            "tool_output": tool_output,
            "recent_memory": memory[-8:],
            "user_query": state.get("user_query"),
        }

        user = HumanMessage(
            content=(
                "Use this JSON context to answer the user:\n"
                f"{json.dumps(context, ensure_ascii=False)}"
            )
        )

        out = llm.invoke([system, user]).content
        return {"response": str(out).strip()}
    except ValueError as e:
        # Provider not configured. This should be explicit for client deployments.
        errors: List[Dict[str, Any]] = list(state.get("errors") or [])
        errors.append({"type": "LLM_NOT_CONFIGURED", "message": str(e)})

        # If we already have grounded info (tools/RAG), still respond.
        has_grounding = bool(state.get("tool_output")) or bool(state.get("retrieved_docs"))
        if has_grounding:
            text, conf = _fallback_response(state)
            return {"response": text, "confidence": conf, "errors": errors}

        msg = (
            "I can help — but the AI model isn’t configured on this server yet.\n\n"
            "Set either:\n"
            "- `GOOGLE_API_KEY` (Gemini), or\n"
            "- `OLLAMA_MODEL` (local Ollama)\n\n"
            "Then restart the backend."
        )
        return {"response": msg, "confidence": 0.3, "errors": errors}
    except Exception as e:  # noqa: BLE001
        # Degrade gracefully, but keep track for escalation/observability.
        errors: List[Dict[str, Any]] = list(state.get("errors") or [])
        errors.append({"type": "LLM_FAILURE", "message": str(e)})
        text, conf = _fallback_response(state)
        return {"response": text, "confidence": conf, "errors": errors}
