from __future__ import annotations

import os
from pathlib import Path
from typing import Dict, List, Tuple

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from app.graph.builder import build_graph


def graph_edges_text() -> str:
    """Return a readable text representation of the graph."""

    # We keep this stable rather than relying on private internals.
    edges: List[Tuple[str, str]] = [
        ("START", "intent_classifier"),
        ("intent_classifier", "rag_retriever"),
        ("intent_classifier", "tool_caller"),
        ("intent_classifier", "response_generator"),
        ("rag_retriever", "response_generator"),
        ("tool_caller", "response_generator"),
        ("response_generator", "memory_handler"),
        ("memory_handler", "escalation_handler"),
        ("escalation_handler", "END"),
    ]

    outgoing: Dict[str, List[str]] = {}
    for src, dst in edges:
        outgoing.setdefault(src, []).append(dst)

    lines: List[str] = ["Graph adjacency:"]
    for src in sorted(outgoing.keys()):
        lines.append(f"- {src} -> {', '.join(outgoing[src])}")
    return "\n".join(lines)


def save_graph_png(path: str) -> None:
    """Save a PNG visualization of the graph (vertical, boxed, LangGraph-style)."""

    edges: List[Tuple[str, str]] = [
        ("START", "intent_classifier"),
        ("intent_classifier", "rag_retriever"),
        ("intent_classifier", "tool_caller"),
        ("intent_classifier", "response_generator"),
        ("rag_retriever", "response_generator"),
        ("tool_caller", "response_generator"),
        ("response_generator", "memory_handler"),
        ("memory_handler", "escalation_handler"),
        ("escalation_handler", "END"),
    ]

    # Fixed layered layout.
    layers: List[List[str]] = [
        ["START"],
        ["intent_classifier"],
        ["rag_retriever", "tool_caller"],
        ["response_generator"],
        ["memory_handler"],
        ["escalation_handler"],
        ["END"],
    ]

    pos: Dict[str, Tuple[float, float]] = {}
    y_step = 1.6
    x_step = 3.0
    top_y = (len(layers) - 1) * y_step

    for layer_index, layer in enumerate(layers):
        y = top_y - (layer_index * y_step)
        if len(layer) == 1:
            pos[layer[0]] = (0.0, y)
            continue
        left = -((len(layer) - 1) * x_step) / 2.0
        for i, node in enumerate(layer):
            pos[node] = (left + (i * x_step), y)

    fig = plt.figure(figsize=(12, 9))
    ax = fig.add_subplot(111)

    # Node styling
    node_w, node_h = 2.8, 0.8
    for node, (x, y) in pos.items():
        box = FancyBboxPatch(
            (x - node_w / 2, y - node_h / 2),
            node_w,
            node_h,
            boxstyle="round,pad=0.15,rounding_size=0.08",
            linewidth=1.2,
            edgecolor="#222222",
            facecolor="#ffffff",
        )
        ax.add_patch(box)
        ax.text(x, y, node, ha="center", va="center", fontsize=10)

    def _arrow(src: str, dst: str) -> None:
        (x1, y1) = pos[src]
        (x2, y2) = pos[dst]
        # Start/end points: clip to box bounds.
        if y2 < y1:
            start = (x1, y1 - node_h / 2)
            end = (x2, y2 + node_h / 2)
        else:
            start = (x1, y1 + node_h / 2)
            end = (x2, y2 - node_h / 2)

        arrow = FancyArrowPatch(
            start,
            end,
            arrowstyle="-|>",
            mutation_scale=14,
            linewidth=1.4,
            color="#222222",
            connectionstyle="arc3,rad=0.0",
        )
        ax.add_patch(arrow)

    for src, dst in edges:
        _arrow(src, dst)

    ax.set_axis_off()
    ax.set_xlim(-6.5, 6.5)
    ax.set_ylim(-1.0, top_y + 1.2)
    plt.tight_layout()

    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(out, format="png", dpi=200)
    plt.close()


def main() -> None:
    # Build graph to ensure it compiles (also validates imports).
    _ = build_graph()

    print(graph_edges_text())

    root = Path(os.getcwd())
    save_graph_png(str(root / "graph_visualization.png"))
    print("Saved graph_visualization.png")


if __name__ == "__main__":
    main()
