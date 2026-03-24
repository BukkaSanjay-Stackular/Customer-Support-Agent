from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from typing import Any, Dict

from app.core.settings import get_settings
from app.core.tracing import configure_tracing, get_langsmith_client
from app.graph.builder import build_graph
from app.graph.state import GraphState
from app.models.chat import ChatRequest, ChatResponse
from app.services.memory_service import get_memory_repo


@dataclass
class ChatService:
    """Service layer that runs the LangGraph workflow."""

    graph: Any

    @staticmethod
    @lru_cache(maxsize=1)
    def get_instance() -> "ChatService":
        graph = build_graph()
        return ChatService(graph=graph)

    def chat(self, req: ChatRequest) -> ChatResponse:
        settings = get_settings()
        configure_tracing(settings)

        trace_id: str | None = None

        memory = []
        if req.conversation_id:
            try:
                repo = get_memory_repo()
                memory = repo.get_recent_messages(req.conversation_id, limit=20)
            except Exception:
                memory = []

        init_state: GraphState = {
            "user_query": req.message,
            "conversation_id": req.conversation_id,
            "retrieved_docs": [],
            "tool_output": {},
            "memory": memory,
            "errors": [],
            "confidence": 0.0,
            "escalate": False,
        }

        out: Dict[str, Any]

        # If tracing is enabled and a LangSmith client is configured, create a top-level traced run.
        tracing_enabled = str(settings.langsmith_tracing or "").strip().lower() in {"1", "true", "yes", "on"}
        client = get_langsmith_client() if tracing_enabled else None

        if client is not None:
            try:
                from langsmith.run_helpers import get_current_run_tree, traceable, tracing_context  # type: ignore

                @traceable(
                    name="graph.chat_turn",
                    metadata={
                        "conversation_id": str(req.conversation_id or ""),
                        "app_env": str(settings.app_env),
                    },
                )
                def _invoke() -> Dict[str, Any]:
                    nonlocal trace_id
                    result = self.graph.invoke(init_state)
                    run_tree = get_current_run_tree()
                    if run_tree is not None:
                        tid = getattr(run_tree, "trace_id", None) or getattr(run_tree, "id", None)
                        if tid is not None:
                            trace_id = str(tid)
                    return result

                project = str(settings.langsmith_project or "").strip().strip('"') or None
                with tracing_context(enabled=True, client=client, project_name=project):
                    out = _invoke()
            except Exception:
                # If tracing fails, do not break the app.
                out = self.graph.invoke(init_state)
        else:
            out = self.graph.invoke(init_state)

        conversation_id = out.get("conversation_id") or req.conversation_id
        if not conversation_id:
            raise ValueError("conversation_id missing")

        return ChatResponse(
            conversation_id=str(conversation_id),
            response=str(out.get("response") or ""),
            intent=str(out.get("intent") or "other"),
            confidence=float(out.get("confidence") or 0.0),
            escalate=bool(out.get("escalate") or False),
            trace_id=trace_id,
            handoff_note=(str(out.get("handoff_note")) if out.get("handoff_note") else None),
        )
