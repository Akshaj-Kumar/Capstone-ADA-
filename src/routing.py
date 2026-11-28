"""Phase 3: Graph Shortest Paths (Dijkstra) and Route Approximation (Nearest-Neighbor TSP).

Combines:
1. Dijkstra's Algorithm with a binary min-heap (heapq) to compute exact shortest
   road paths between the depot and all required parcel delivery stops.
2. Nearest-Neighbor Traveling Salesperson Problem (TSP) heuristic over the
   resulting shortest-path metric to construct a fast, closed delivery tour.
"""

from __future__ import annotations

import heapq
import math
from typing import Dict, List, Tuple

from src.graph import RoadGraph
from src.models import RouteLeg, RoutePlan, ShortestPathResult


def dijkstra_single_source(
    graph: RoadGraph,
    source: str,
) -> Tuple[Dict[str, float], Dict[str, str | None]]:
    """Run Dijkstra's single-source shortest path algorithm from `source`.

    Time Complexity:  O((V + E) log V) using binary min-heap.
    Space Complexity: O(V) for distance, predecessor, and heap entries.

    Args:
        graph: Weighted RoadGraph with non-negative edge weights.
        source: Starting vertex ID.

    Returns:
        Tuple of (distances, predecessors):
            distances[v] = shortest distance from source to v (math.inf if unreachable).
            predecessors[v] = previous vertex on shortest path from source (None for source/unreachable).
    """
    if source not in graph.nodes:
        raise KeyError(f"Source node '{source}' not found in RoadGraph")

    distances: Dict[str, float] = {node_id: math.inf for node_id in graph.nodes}
    predecessors: Dict[str, str | None] = {node_id: None for node_id in graph.nodes}
    distances[source] = 0.0

    # Min-heap stores (accumulated_distance, node_id).
    pq: List[Tuple[float, str]] = [(0.0, source)]

    while pq:
        curr_dist, u = heapq.heappop(pq)

        # Skip stale heap entries whose distance has already been improved.
        if curr_dist > distances[u]:
            continue

        for v, weight in graph.neighbors(u):
            candidate_dist = curr_dist + weight
            if candidate_dist < distances[v]:
                distances[v] = candidate_dist
                predecessors[v] = u
                heapq.heappush(pq, (candidate_dist, v))

    return distances, predecessors


def reconstruct_path(
    predecessors: Dict[str, str | None],
    source: str,
    target: str,
) -> List[str]:
    """Reconstruct shortest path from `source` to `target` using predecessor links."""
    if source == target:
        return [source]

    path: List[str] = []
    cursor: str | None = target
    while cursor is not None:
        path.append(cursor)
        if cursor == source:
            break
        cursor = predecessors[cursor]

    if not path or path[-1] != source:
        return []

    path.reverse()
    return path


def compute_all_stops_shortest_paths(
    graph: RoadGraph,
    stops: List[str],
) -> Tuple[Dict[str, Dict[str, float]], Dict[Tuple[str, str], ShortestPathResult]]:
    """Compute shortest paths between every pair of stops in `stops`.

    Runs Dijkstra once per stop in `stops` (k runs -> O(k * (V + E) log V)).
    """
    matrix: Dict[str, Dict[str, float]] = {}
    results: Dict[Tuple[str, str], ShortestPathResult] = {}

    for src in stops:
        distances, predecessors = dijkstra_single_source(graph, src)
        matrix[src] = {}
        for dst in stops:
            dist = distances[dst]
            if math.isinf(dist):
                raise ValueError(f"Delivery stop '{dst}' is unreachable from '{src}' in RoadGraph")
            path = reconstruct_path(predecessors, src, dst)
            matrix[src][dst] = dist
            results[(src, dst)] = ShortestPathResult(
                source=src,
                target=dst,
                distance=dist,
                path=path,
            )

    return matrix, results


def nearest_neighbor_tsp(
    depot_id: str,
    required_stops: List[str],
    distance_matrix: Dict[str, Dict[str, float]],
    shortest_paths: Dict[Tuple[str, str], ShortestPathResult],
) -> RoutePlan:
    """Construct a closed delivery tour via Nearest-Neighbor TSP approximation.

    Starts at `depot_id`, greedily visits the closest unvisited stop according to
    Dijkstra shortest-path distances (breaking ties deterministically by stop ID),
    and returns to `depot_id`.

    Time Complexity: O(k^2) where k = len(required_stops) + 1.
    """
    # Remove depot if a parcel happens to target the depot itself, and deduplicate stops.
    unvisited = sorted({stop for stop in required_stops if stop != depot_id})

    if not unvisited:
        return RoutePlan(
            depot_id=depot_id,
            stop_sequence=[depot_id],
            legs=[],
            full_road_path=[depot_id],
            total_distance=0.0,
            shortest_path_matrix=distance_matrix,
            shortest_paths=shortest_paths,
        )

    stop_sequence: List[str] = [depot_id]
    current = depot_id

    while unvisited:
        # Select nearest unvisited stop; tie-break alphabetically for reproducibility.
        next_stop = min(unvisited, key=lambda s: (distance_matrix[current][s], s))
        stop_sequence.append(next_stop)
        unvisited.remove(next_stop)
        current = next_stop

    # Return to depot to close the delivery loop.
    stop_sequence.append(depot_id)

    legs: List[RouteLeg] = []
    full_road_path: List[str] = [depot_id]
    total_distance = 0.0

    for idx in range(len(stop_sequence) - 1):
        u = stop_sequence[idx]
        v = stop_sequence[idx + 1]
        sp = shortest_paths[(u, v)]
        legs.append(
            RouteLeg(
                from_stop=u,
                to_stop=v,
                distance=sp.distance,
                road_path=list(sp.path),
            )
        )
        total_distance += sp.distance
        # Append road_path[1:] to avoid duplicating the shared junction stop.
        full_road_path.extend(sp.path[1:])

    return RoutePlan(
        depot_id=depot_id,
        stop_sequence=stop_sequence,
        legs=legs,
        full_road_path=full_road_path,
        total_distance=round(total_distance, 4),
        shortest_path_matrix=distance_matrix,
        shortest_paths=shortest_paths,
    )


def format_shortest_path_matrix(
    stops: List[str],
    matrix: Dict[str, Dict[str, float]],
    max_stops: int = 12,
) -> str:
    """Format the all-stops Dijkstra shortest-path distance matrix as an ASCII table."""
    if len(stops) > max_stops:
        return (
            f"(Shortest-path matrix is {len(stops)}x{len(stops)}; "
            f"showing summary only — {len(stops)} stops processed)"
        )

    col_w = max(7, max(len(s) for s in stops) + 1)
    header = f"{'From\\To':<{col_w}} | " + " ".join(f"{s:>{col_w}}" for s in stops)
    sep = "-" * len(header)
    lines = [header, sep]

    for src in stops:
        row_vals = " ".join(f"{matrix[src][dst]:>{col_w}.2f}" for dst in stops)
        lines.append(f"{src:<{col_w}} | {row_vals}")

    return "\n".join(lines)
