from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Tuple

from langchain_core.messages import SystemMessage

from app.core.settings import get_settings
from app.graph.state import GraphState
from app.services.llm import get_llm


INTENTS = ["faq", "order_tracking", "refund", "technical_issue", "other"]


SMALL_TALK = {
    "how are you",
    "how is your day",
    "how's your day",
    "hi",
    "hello",
    "hey",
}


def _best_effort_parse_json_object(text: str) -> Dict[str, Any]:
    """Parse a JSON object from LLM output.

    Gemini/Ollama sometimes wrap JSON in prose or code fences.
    """

    raw = (text or "").strip()
    try:
        return json.loads(raw)
    except Exception:
        pass

    # Strip fenced blocks
    raw = re.sub(r"^```(?:json)?\s*", "", raw, flags=re.IGNORECASE)
    raw = re.sub(r"\s*```$", "", raw)

    # Find first {...} block
    m = re.search(r"\{.*\}", raw, flags=re.DOTALL)
    if not m:
        raise ValueError("No JSON object found in LLM output")
    return json.loads(m.group(0))


def _find_last_match(pattern: str, texts: List[str]) -> str | None:
    rx = re.compile(pattern)
    for t in reversed(texts):
        if not t:
            continue
        matches = rx.findall(t)
        if matches:
            return str(matches[-1])
    return None


def _extract_entities(user_query: str, memory: List[Dict[str, Any]] | None = None) -> Dict[str, Any]:
    entities: Dict[str, Any] = {}

    # Exact-match identifiers for mock data
    order_match = re.search(r"\bORD-\d+\b", user_query)
    if order_match:
        entities["order_id"] = order_match.group(0)

    user_match = re.search(r"\bUSR-\d+\b", user_query)
    if user_match:
        entities["user_id"] = user_match.group(0)

    q = user_query.lower()
    needs_reset = any(k in q for k in ["reset password", "forgot password", "password reset"])
    entities["needs_password_reset"] = needs_reset

    # If the user doesn't repeat IDs every message, reuse the most recent ID from memory.
    if memory:
        mem_texts = [str(m.get("content") or "") for m in memory]

        if not entities.get("order_id"):
            last_order = _find_last_match(r"\bORD-\d+\b", mem_texts)
            if last_order:
                entities["order_id"] = last_order

        if not entities.get("user_id"):
            last_user = _find_last_match(r"\bUSR-\d+\b", mem_texts)
            if last_user:
                entities["user_id"] = last_user

    return entities


def _heuristic_intent(user_query: str) -> Tuple[str, float]:
    q = user_query.lower()
    if any(phrase == q.strip() or phrase in q for phrase in SMALL_TALK):
        return "other", 0.9
    if "refund" in q or "chargeback" in q:
        return "refund", 0.8
    if any(k in q for k in ["cancel", "cancellation", "cancel my order", "stop this order"]):
        return "order_tracking", 0.75
    if any(k in q for k in ["change address", "change the address", "update address", "delivery address"]):
        return "order_tracking", 0.75
    if "track" in q or "tracking" in q or "where is my order" in q:
        return "order_tracking", 0.8
    # Order issues are most commonly tracking/status questions; we route there and
    # ask for an order id if missing.
    if any(k in q for k in ["my order", "order issue", "issues with my order", "problem with my order", "order status"]):
        return "order_tracking", 0.65
    if "reset password" in q or "forgot password" in q or "login" in q:
        return "technical_issue", 0.75
    if any(k in q for k in ["hours", "policy", "help", "how do i", "what is"]):
        return "faq", 0.7
    return "other", 0.4


def intent_classifier(state: GraphState) -> Dict[str, Any]:
    """Classify intent and extract entities.

    Uses Gemini when configured; otherwise falls back to a simple heuristic.
    """

    settings = get_settings()
    user_query = (state.get("user_query") or "").strip()
    if not user_query:
        raise ValueError("user_query is required")

    entities = _extract_entities(user_query, memory=list(state.get("memory") or []))

    intent: str
    confidence: float

    errors: List[Dict[str, Any]] = list(state.get("errors") or [])

    # Fast-path: if the heuristic is confident, skip the LLM call (much faster, more reliable).
    fast_intent, fast_conf = _heuristic_intent(user_query)
    if fast_conf >= 0.75:
        intent, confidence = fast_intent, fast_conf
        q = user_query.lower()
        has_order_id = bool(entities.get("order_id"))
        has_user_id = bool(entities.get("user_id"))
        needs_reset = bool(entities.get("needs_password_reset"))

        if "refund" in q or "chargeback" in q:
            intent = "refund"
            confidence = max(confidence, 0.75)
        elif "cancel" in q or "cancellation" in q:
            intent = "order_tracking"
            confidence = max(confidence, 0.65)
        elif needs_reset:
            intent = "technical_issue"
            confidence = max(confidence, 0.7)
        elif has_order_id and intent == "other":
            intent = "order_tracking"
            confidence = max(confidence, 0.65)
        elif "order" in q and intent == "other":
            intent = "order_tracking"
            confidence = max(confidence, 0.6)

        rag_index = intent if intent in {"faq", "order_tracking", "refund", "technical_issue"} else "faq"
        return {
            "intent": intent,
            "confidence": confidence,
            "entities": entities,
            "rag_index": rag_index,
            "errors": errors,
        }

    try:
        llm = get_llm(settings)
        schema = {
            "type": "object",
            "properties": {
                "intent": {"type": "string", "enum": INTENTS},
                "confidence": {"type": "number"},
            },
            "required": ["intent", "confidence"],
        }

        msg = SystemMessage(
            content=(
                "You are an intent classifier for customer support. "
                "Return ONLY a JSON object matching this JSON Schema:\n"
                f"{json.dumps(schema)}\n"
                "User query:\n"
                f"{user_query}"
            )
        )
        out = llm.invoke([msg]).content
        parsed = _best_effort_parse_json_object(str(out))
        intent = str(parsed.get("intent", "other")).strip().lower()
        confidence = float(parsed.get("confidence", 0.4))
        if intent not in INTENTS:
            intent = "other"
            confidence = min(confidence, 0.4)
    except Exception as e:  # noqa: BLE001
        errors.append({"type": "LLM_CLASSIFIER_FALLBACK", "message": str(e)})
        intent, confidence = _heuristic_intent(user_query)

    # Deterministic post-processing to avoid getting stuck in "other" when we have strong entities.
    q = user_query.lower()
    has_order_id = bool(entities.get("order_id"))
    has_user_id = bool(entities.get("user_id"))
    needs_reset = bool(entities.get("needs_password_reset"))

    if "refund" in q or "chargeback" in q:
        intent = "refund"
        confidence = max(confidence, 0.75)
    elif "cancel" in q or "cancellation" in q:
        intent = "order_tracking"
        confidence = max(confidence, 0.65)
    elif "change address" in q or "delivery address" in q:
        intent = "order_tracking"
        confidence = max(confidence, 0.65)
    elif needs_reset:
        intent = "technical_issue"
        confidence = max(confidence, 0.7)
    elif has_order_id and intent == "other":
        intent = "order_tracking"
        confidence = max(confidence, 0.65)
    elif "order" in q and intent == "other":
        intent = "order_tracking"
        confidence = max(confidence, 0.6)

    rag_index = intent if intent in {"faq", "order_tracking", "refund", "technical_issue"} else "faq"

    return {
        "intent": intent,
        "confidence": confidence,
        "entities": entities,
        "rag_index": rag_index,
        "errors": errors,
    }
