"""Weighted road network graph representation and serialization helpers.

Uses an adjacency-list representation (dict[str, list[tuple[str, float]]]) so
Dijkstra's Algorithm runs in O((V + E) log V) time rather than O(V^2) matrix scans.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Iterable, List, Tuple

from src.models import DeliveryPoint, Parcel


class RoadGraph:
    """Undirected (or directed) weighted graph of courier hubs and delivery points."""

    def __init__(self, directed: bool = False) -> None:
        self.directed = directed
        self.nodes: Dict[str, DeliveryPoint] = {}
        self.adjacency: Dict[str, List[Tuple[str, float]]] = {}

    def add_node(self, point: DeliveryPoint) -> None:
        """Register a DeliveryPoint node in the graph."""
        self.nodes[point.node_id] = point
        self.adjacency.setdefault(point.node_id, [])

    def add_edge(self, u: str, v: str, weight: float) -> None:
        """Add a weighted road edge between node u and node v.

        Args:
            u: Source node ID.
            v: Destination node ID.
            weight: Non-negative road distance (e.g., km).
        """
        if weight < 0:
            raise ValueError(f"Dijkstra requires non-negative edge weights; got {weight} for ({u}, {v})")
        if u not in self.nodes or v not in self.nodes:
            raise KeyError(f"Both nodes must be added before edge ({u}, {v})")

        self._upsert_neighbor(u, v, float(weight))
        if not self.directed and u != v:
            self._upsert_neighbor(v, u, float(weight))

    def _upsert_neighbor(self, src: str, dst: str, weight: float) -> None:
        """Insert or update neighbor weight while avoiding duplicate parallel entries."""
        neighbors = self.adjacency[src]
        for idx, (existing_dst, existing_w) in enumerate(neighbors):
            if existing_dst == dst:
                # Keep the shorter road if duplicate edge definitions exist.
                if weight < existing_w:
                    neighbors[idx] = (dst, weight)
                return
        neighbors.append((dst, weight))

    def neighbors(self, node_id: str) -> List[Tuple[str, float]]:
        """Return list of (neighbor_id, edge_weight) pairs for node_id."""
        if node_id not in self.adjacency:
            raise KeyError(f"Unknown node_id: {node_id}")
        return self.adjacency[node_id]

    @property
    def num_vertices(self) -> int:
        return len(self.nodes)

    @property
    def num_edges(self) -> int:
        total_entries = sum(len(nbrs) for nbrs in self.adjacency.values())
        return total_entries if self.directed else total_entries // 2

    def get_depot_id(self) -> str:
        """Return the unique depot node ID."""
        depots = [node_id for node_id, pt in self.nodes.items() if pt.is_depot]
        if len(depots) != 1:
            raise ValueError(f"Expected exactly 1 depot node, found {depots}")
        return depots[0]

    def format_adjacency_list(self, max_nodes: int | None = None) -> str:
        """Return a readable string representation of the adjacency list."""
        lines: List[str] = []
        sorted_ids = sorted(self.adjacency.keys())
        if max_nodes is not None and len(sorted_ids) > max_nodes:
            shown_ids = sorted_ids[:max_nodes]
            truncated = len(sorted_ids) - max_nodes
        else:
            shown_ids = sorted_ids
            truncated = 0

        for node_id in shown_ids:
            nbrs = sorted(self.adjacency[node_id], key=lambda item: item[0])
            nbr_str = ", ".join(f"{dst} ({w:.2f} km)" for dst, w in nbrs)
            tag = " [DEPOT]" if self.nodes[node_id].is_depot else ""
            lines.append(f"  {node_id}{tag:<8} -> {nbr_str}")

        if truncated > 0:
            lines.append(f"  ... ({truncated} more nodes omitted)")
        return "\n".join(lines)


def load_scenario_from_json(path: str | Path) -> Tuple[str, int, RoadGraph, List[Parcel]]:
    """Load a courier scenario (graph, parcels, vehicle capacity) from JSON."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    dataset_name = data["dataset_name"]
    capacity = int(data["vehicle_capacity"])

    graph = RoadGraph(directed=bool(data.get("directed", False)))
    for node_raw in data["nodes"]:
        graph.add_node(
            DeliveryPoint(
                node_id=node_raw["id"],
                name=node_raw["name"],
                x=float(node_raw["x"]),
                y=float(node_raw["y"]),
                is_depot=bool(node_raw.get("is_depot", False)),
            )
        )

    for edge_raw in data["edges"]:
        graph.add_edge(edge_raw["u"], edge_raw["v"], float(edge_raw["weight"]))

    parcels = [
        Parcel(
            parcel_id=p["id"],
            destination_id=p["destination"],
            weight=int(p["weight"]),
            priority=int(p["priority"]),
            deadline=int(p["deadline"]),
            value=int(p["value"]),
        )
        for p in data["parcels"]
    ]
    return dataset_name, capacity, graph, parcels


def save_scenario_to_json(
    path: str | Path,
    dataset_name: str,
    capacity: int,
    graph: RoadGraph,
    parcels: Iterable[Parcel],
) -> None:
    """Serialize a courier scenario cleanly to a JSON file."""
    seen_edges = set()
    edges_payload = []
    for u in sorted(graph.adjacency.keys()):
        for v, w in sorted(graph.adjacency[u], key=lambda item: item[0]):
            edge_key = (u, v) if graph.directed else tuple(sorted((u, v)))
            if edge_key not in seen_edges:
                seen_edges.add(edge_key)
                edges_payload.append({"u": u, "v": v, "weight": round(w, 3)})

    payload = {
        "dataset_name": dataset_name,
        "vehicle_capacity": capacity,
        "directed": graph.directed,
        "nodes": [
            {
                "id": pt.node_id,
                "name": pt.name,
                "x": round(pt.x, 2),
                "y": round(pt.y, 2),
                "is_depot": pt.is_depot,
            }
            for pt in sorted(graph.nodes.values(), key=lambda p: (not p.is_depot, p.node_id))
        ],
        "edges": edges_payload,
        "parcels": [
            {
                "id": p.parcel_id,
                "destination": p.destination_id,
                "weight": p.weight,
                "priority": p.priority,
                "deadline": p.deadline,
                "value": p.value,
            }
            for p in parcels
        ],
    }

    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
