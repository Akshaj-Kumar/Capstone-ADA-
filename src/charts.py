"""Pure-Python SVG chart and route-map generator (zero external dependencies).

Generates publication-clean SVG artifacts for Phase 4 & Phase 5 evidence:
1. Runtime scaling & step-breakdown SVG chart across benchmark input sizes.
2. Road network & TSP route map visualization SVG highlighting selected tour legs.
"""

from __future__ import annotations

from html import escape
from pathlib import Path
from typing import Dict, List

from src.graph import RoadGraph
from src.models import RoutePlan


def write_runtime_chart_svg(
    records: List[Dict[str, float | int | str]],
    output_path: str | Path,
) -> Path:
    """Render a multi-series SVG runtime chart comparing all major pipeline steps.

    Args:
        records: List of benchmark metric dicts containing keys:
            label, sorting_ms, knapsack_ms, dijkstra_ms, tsp_ms, total_ms.
        output_path: Destination .svg file path.
    """
    width = 920
    height = 500
    margin_left = 80
    margin_right = 210
    margin_top = 60
    margin_bottom = 85
    plot_w = width - margin_left - margin_right
    plot_h = height - margin_top - margin_bottom

    series_spec = [
        ("total_ms", "Total Pipeline", "#1f2937", 3.0),
        ("knapsack_ms", "0/1 Knapsack DP", "#dc2626", 2.2),
        ("dijkstra_ms", "Dijkstra Shortest Paths", "#2563eb", 2.2),
        ("sorting_ms", "Merge Sort", "#16a34a", 2.2),
        ("tsp_ms", "Nearest-Neighbor TSP", "#d97706", 2.2),
    ]

    max_y = max(float(r["total_ms"]) for r in records) if records else 1.0
    max_y = max(max_y * 1.15, 0.5)
    n = len(records)

    def x_pos(idx: int) -> float:
        if n <= 1:
            return margin_left + plot_w / 2.0
        return margin_left + (idx / (n - 1)) * plot_w

    def y_pos(val: float) -> float:
        return margin_top + plot_h - (val / max_y) * plot_h

    svg_parts: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" style="font-family: Segoe UI, Arial, sans-serif; background: #ffffff;">',
        f'<text x="{width / 2}" y="30" text-anchor="middle" font-size="18" font-weight="bold" fill="#111827">'
        "Courier Planning System — Runtime Scaling by Algorithmic Step</text>",
    ]

    # Grid lines and Y-axis ticks
    num_ticks = 5
    for t in range(num_ticks + 1):
        val = (max_y / num_ticks) * t
        y = y_pos(val)
        svg_parts.append(
            f'<line x1="{margin_left}" y1="{y:.1f}" x2="{margin_left + plot_w}" y2="{y:.1f}" '
            f'stroke="#e5e7eb" stroke-width="1" />'
        )
        svg_parts.append(
            f'<text x="{margin_left - 10}" y="{y + 4:.1f}" text-anchor="end" font-size="11" fill="#4b5563">'
            f"{val:.2f} ms</text>"
        )

    # Axes
    svg_parts.append(
        f'<line x1="{margin_left}" y1="{margin_top}" x2="{margin_left}" y2="{margin_top + plot_h}" '
        f'stroke="#374151" stroke-width="1.5" />'
    )
    svg_parts.append(
        f'<line x1="{margin_left}" y1="{margin_top + plot_h}" x2="{margin_left + plot_w}" y2="{margin_top + plot_h}" '
        f'stroke="#374151" stroke-width="1.5" />'
    )

    # X-axis labels
    for idx, rec in enumerate(records):
        x = x_pos(idx)
        svg_parts.append(
            f'<line x1="{x:.1f}" y1="{margin_top + plot_h}" x2="{x:.1f}" y2="{margin_top + plot_h + 5}" '
            f'stroke="#374151" stroke-width="1" />'
        )
        svg_parts.append(
            f'<text x="{x:.1f}" y="{margin_top + plot_h + 22}" text-anchor="middle" font-size="11" fill="#374151">'
            f"{escape(str(rec['label']))}</text>"
        )
        svg_parts.append(
            f'<text x="{x:.1f}" y="{margin_top + plot_h + 37}" text-anchor="middle" font-size="10" fill="#6b7280">'
            f"n={rec['num_parcels']}, V={rec['num_nodes']}, W={rec['capacity']}</text>"
        )

    svg_parts.append(
        f'<text x="{margin_left + plot_w / 2}" y="{height - 16}" text-anchor="middle" font-size="12" font-weight="bold" fill="#111827">'
        "Dataset Scale (Parcels n, Graph Vertices V, Capacity W)</text>"
    )

    # Plot series lines and data markers
    for key, label, color, stroke_w in series_spec:
        pts = [f"{x_pos(i):.1f},{y_pos(float(r[key])):.1f}" for i, r in enumerate(records)]
        svg_parts.append(
            f'<polyline fill="none" stroke="{color}" stroke-width="{stroke_w}" points="{" ".join(pts)}" />'
        )
        for i, r in enumerate(records):
            cx = x_pos(i)
            cy = y_pos(float(r[key]))
            svg_parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="4" fill="{color}" />')

    # Legend
    legend_x = margin_left + plot_w + 20
    legend_y = margin_top + 15
    svg_parts.append(
        f'<rect x="{legend_x - 10}" y="{legend_y - 18}" width="185" height="{len(series_spec) * 28 + 20}" '
        f'rx="6" fill="#f9fafb" stroke="#d1d5db" />'
    )
    for idx, (_, label, color, stroke_w) in enumerate(series_spec):
        ly = legend_y + idx * 28
        svg_parts.append(
            f'<line x1="{legend_x}" y1="{ly}" x2="{legend_x + 22}" y2="{ly}" '
            f'stroke="{color}" stroke-width="{stroke_w}" />'
        )
        svg_parts.append(f'<circle cx="{legend_x + 11}" cy="{ly}" r="3.5" fill="{color}" />')
        svg_parts.append(
            f'<text x="{legend_x + 30}" y="{ly + 4}" font-size="11.5" fill="#111827">{escape(label)}</text>'
        )

    svg_parts.append("</svg>")
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(svg_parts), encoding="utf-8")
    return out


def write_route_map_svg(
    graph: RoadGraph,
    route_plan: RoutePlan,
    title: str,
    output_path: str | Path,
) -> Path:
    """Render an SVG map of the road network with the planned TSP route highlighted."""
    width = 820
    height = 540
    pad = 65

    xs = [pt.x for pt in graph.nodes.values()]
    ys = [pt.y for pt in graph.nodes.values()]
    min_x, max_x = min(xs), max(xs)
    min_y, max_y = min(ys), max(ys)
    span_x = max(max_x - min_x, 1.0)
    span_y = max(max_y - min_y, 1.0)

    def sx(x: float) -> float:
        return pad + ((x - min_x) / span_x) * (width - 2 * pad)

    def sy(y: float) -> float:
        # Flip Y so higher map coordinates appear toward the top.
        return height - pad - ((y - min_y) / span_y) * (height - 2 * pad - 30)

    # Identify active route road segments.
    route_edges = set()
    for leg in route_plan.legs:
        for i in range(len(leg.road_path) - 1):
            a, b = leg.road_path[i], leg.road_path[i + 1]
            route_edges.add(tuple(sorted((a, b))))

    svg: List[str] = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" style="font-family: Segoe UI, Arial, sans-serif; background: #ffffff;">',
        f'<text x="{width / 2}" y="28" text-anchor="middle" font-size="17" font-weight="bold" fill="#111827">'
        f"{escape(title)}</text>",
        f'<text x="{width / 2}" y="48" text-anchor="middle" font-size="12" fill="#4b5563">'
        f"Tour: {escape(' -> '.join(route_plan.stop_sequence))} | Total Distance: {route_plan.total_distance:.2f} km</text>",
    ]

    # Draw base road edges.
    drawn = set()
    for u, nbrs in graph.adjacency.items():
        for v, w in nbrs:
            key = tuple(sorted((u, v)))
            if key in drawn:
                continue
            drawn.add(key)
            x1, y1 = sx(graph.nodes[u].x), sy(graph.nodes[u].y)
            x2, y2 = sx(graph.nodes[v].x), sy(graph.nodes[v].y)
            is_active = key in route_edges
            stroke = "#2563eb" if is_active else "#d1d5db"
            sw = "3.5" if is_active else "1.5"
            svg.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{stroke}" stroke-width="{sw}" />')
            mx, my = (x1 + x2) / 2.0, (y1 + y2) / 2.0
            label_color = "#1d4ed8" if is_active else "#6b7280"
            svg.append(
                f'<text x="{mx:.1f}" y="{my - 4:.1f}" text-anchor="middle" font-size="10" fill="{label_color}">'
                f"{w:.1f}</text>"
            )

    visited_stops = set(route_plan.stop_sequence)
    for node_id, pt in graph.nodes.items():
        cx, cy = sx(pt.x), sy(pt.y)
        if pt.is_depot:
            fill, radius = "#dc2626", 11
        elif node_id in visited_stops:
            fill, radius = "#16a34a", 9
        else:
            fill, radius = "#6b7280", 7
        svg.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{radius}" fill="{fill}" stroke="#ffffff" stroke-width="2" />')
        svg.append(
            f'<text x="{cx:.1f}" y="{cy - radius - 6:.1f}" text-anchor="middle" font-size="11" font-weight="bold" fill="#111827">'
            f"{escape(node_id)}</text>"
        )

    svg.append("</svg>")
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(svg), encoding="utf-8")
    return out
