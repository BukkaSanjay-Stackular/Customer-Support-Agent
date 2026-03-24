from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from app.agents.escalation_handler import escalation_handler
from app.agents.intent_classifier import intent_classifier
from app.agents.memory_handler import memory_handler
from app.agents.rag_retriever import rag_retriever
from app.agents.response_generator import response_generator
from app.agents.tool_caller import tool_caller
from app.graph.routes import route_next_node
from app.graph.state import GraphState


def build_graph():
    """Build and compile the LangGraph workflow."""

    graph = StateGraph(GraphState)

    graph.add_node("intent_classifier", intent_classifier)
    graph.add_node("rag_retriever", rag_retriever)
    graph.add_node("tool_caller", tool_caller)
    graph.add_node("response_generator", response_generator)
    graph.add_node("memory_handler", memory_handler)
    graph.add_node("escalation_handler", escalation_handler)

    graph.add_edge(START, "intent_classifier")

    graph.add_conditional_edges(
        "intent_classifier",
        route_next_node,
        {
            "rag_retriever": "rag_retriever",
            "tool_caller": "tool_caller",
            "response_generator": "response_generator",
        },
    )

    graph.add_edge("rag_retriever", "response_generator")

    graph.add_edge("tool_caller", "response_generator")

    graph.add_edge("response_generator", "memory_handler")
    graph.add_edge("memory_handler", "escalation_handler")
    graph.add_edge("escalation_handler", END)

    return graph.compile()
