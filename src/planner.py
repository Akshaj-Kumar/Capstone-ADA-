"""End-to-end Intelligent Courier Planning System orchestrator.

Integrates Phase 2 (Merge Sort + 0/1 Knapsack DP) and Phase 3 (Dijkstra +
Nearest-Neighbor TSP) while recording high-resolution step timings for Phase 4.
"""

from __future__ import annotations

import time
from typing import List

from src.graph import RoadGraph
from src.knapsack import solve_knapsack_dp
from src.models import CourierPlanResult, Parcel, StepTimings
from src.routing import compute_all_stops_shortest_paths, nearest_neighbor_tsp
from src.sorting import merge_sort_parcels


def plan_courier_delivery(
    dataset_name: str,
    graph: RoadGraph,
    parcels: List[Parcel],
    vehicle_capacity: int,
    retain_dp_table: bool = True,
) -> CourierPlanResult:
    """Run the full courier planning pipeline and record per-step runtimes.

    Args:
        dataset_name: Descriptive dataset label.
        graph: Weighted RoadGraph containing one depot and delivery points.
        parcels: List of pending Parcel objects.
        vehicle_capacity: Maximum vehicle weight capacity (kg).
        retain_dp_table: Keep full 2D DP table for display/verification.

    Returns:
        CourierPlanResult with packing plan, route plan, and StepTimings.
    """
    depot_id = graph.get_depot_id()
    for parcel in parcels:
        if parcel.destination_id not in graph.nodes:
            raise KeyError(
                f"Parcel {parcel.parcel_id} destination '{parcel.destination_id}' "
                "does not exist in RoadGraph"
            )

    t_total_start = time.perf_counter()

    # Phase 2A: Prioritize parcels via Merge Sort.
    t0 = time.perf_counter()
    sorted_parcels = merge_sort_parcels(parcels)
    sorting_ms = (time.perf_counter() - t0) * 1000.0

    # Phase 2B: Optimize single-trip packing via 0/1 Knapsack DP.
    t1 = time.perf_counter()
    packing_plan = solve_knapsack_dp(
        sorted_parcels=sorted_parcels,
        capacity=vehicle_capacity,
        retain_dp_table=retain_dp_table,
    )
    knapsack_ms = (time.perf_counter() - t1) * 1000.0

    # Phase 3A: Compute all-stops shortest paths via Dijkstra's Algorithm.
    t2 = time.perf_counter()
    active_stops = [depot_id] + [s for s in packing_plan.required_stops if s != depot_id]
    distance_matrix, shortest_paths = compute_all_stops_shortest_paths(graph, active_stops)
    dijkstra_ms = (time.perf_counter() - t2) * 1000.0

    # Phase 3B: Build closed tour via Nearest-Neighbor TSP approximation.
    t3 = time.perf_counter()
    route_plan = nearest_neighbor_tsp(
        depot_id=depot_id,
        required_stops=packing_plan.required_stops,
        distance_matrix=distance_matrix,
        shortest_paths=shortest_paths,
    )
    tsp_ms = (time.perf_counter() - t3) * 1000.0

    total_ms = (time.perf_counter() - t_total_start) * 1000.0

    return CourierPlanResult(
        dataset_name=dataset_name,
        depot_id=depot_id,
        packing_plan=packing_plan,
        route_plan=route_plan,
        timings=StepTimings(
            sorting_ms=sorting_ms,
            knapsack_ms=knapsack_ms,
            dijkstra_ms=dijkstra_ms,
            tsp_ms=tsp_ms,
            total_ms=total_ms,
        ),
    )
