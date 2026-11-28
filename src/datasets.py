"""Dataset builders and deterministic generators for Phase 4 multi-size testing.

Provides:
1. A curated small dataset (8 parcels, 7 road nodes, capacity 15 kg) crafted so
   the full DP table, Merge Sort tie-breaking, and indirect Dijkstra paths are
   easy to inspect by hand.
2. Medium (40 parcels, 20 nodes) and Large (200 parcels, 60 nodes) datasets.
3. A deterministic parametric generator for scaling benchmarks across arbitrary
   parcel counts, graph sizes, and capacities.
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import List, Tuple

from src.graph import RoadGraph, save_scenario_to_json
from src.models import DeliveryPoint, Parcel


def build_small_scenario() -> Tuple[str, int, RoadGraph, List[Parcel]]:
    """Create the curated small courier scenario (8 parcels, 7 nodes, capacity 15 kg).

    Design highlights:
        - P002 and P006 share deadline=2 and priority=4 to demonstrate Merge Sort stability.
        - Indirect paths (e.g. DEPOT -> J1 -> D3 = 5.5 km vs direct DEPOT -> D3 = 9.0 km)
          demonstrate Dijkstra's Algorithm finding non-obvious shortest routes.
        - Parcel weights/values are chosen so greedy value/weight picks suboptimally
          compared to exact 0/1 Knapsack DP.
    """
    graph = RoadGraph(directed=False)
    nodes = [
        DeliveryPoint("DEPOT", "Central Dispatch Hub", 10.0, 50.0, is_depot=True),
        DeliveryPoint("J1", "Midtown Junction", 35.0, 52.0, is_depot=False),
        DeliveryPoint("D1", "North Tech Park", 32.0, 82.0, is_depot=False),
        DeliveryPoint("D2", "East Market Plaza", 68.0, 72.0, is_depot=False),
        DeliveryPoint("D3", "Downtown Tower", 64.0, 46.0, is_depot=False),
        DeliveryPoint("D4", "South Harbour", 44.0, 16.0, is_depot=False),
        DeliveryPoint("D5", "West University", 86.0, 22.0, is_depot=False),
    ]
    for pt in nodes:
        graph.add_node(pt)

    edges = [
        ("DEPOT", "J1", 2.5),
        ("DEPOT", "D1", 4.2),
        ("DEPOT", "D4", 5.8),
        ("DEPOT", "D3", 9.0),  # Congested direct arterial; DEPOT->J1->D3 is 5.5 km
        ("J1", "D1", 3.1),
        ("J1", "D2", 4.4),
        ("J1", "D3", 3.0),
        ("J1", "D4", 4.0),
        ("D1", "D2", 3.8),
        ("D2", "D3", 2.7),
        ("D2", "D5", 5.6),
        ("D3", "D4", 3.9),
        ("D3", "D5", 3.4),
        ("D4", "D5", 4.7),
    ]
    for u, v, w in edges:
        graph.add_edge(u, v, w)

    # Note: capacity = 15 kg.
    parcels = [
        Parcel("P001", "D2", weight=6, priority=3, deadline=4, value=54),
        Parcel("P002", "D1", weight=4, priority=4, deadline=2, value=42),
        Parcel("P003", "D3", weight=5, priority=5, deadline=1, value=60),
        Parcel("P004", "D4", weight=7, priority=2, deadline=5, value=48),
        Parcel("P005", "D5", weight=3, priority=4, deadline=3, value=34),
        Parcel("P006", "D2", weight=4, priority=4, deadline=2, value=39),
        Parcel("P007", "D3", weight=2, priority=3, deadline=3, value=22),
        Parcel("P008", "D5", weight=8, priority=5, deadline=1, value=70),
    ]
    return "Small Curated City (8 parcels, 7 nodes)", 15, graph, parcels


def generate_synthetic_scenario(
    dataset_name: str,
    num_parcels: int,
    num_nodes: int,
    vehicle_capacity: int,
    seed: int = 42,
) -> Tuple[str, int, RoadGraph, List[Parcel]]:
    """Deterministically generate a connected road graph and parcel batch.

    Constructs a connected backbone spanning tree first (guaranteeing reachability),
    then adds extra cross-city shortcuts based on Euclidean proximity.
    """
    if num_nodes < 2:
        raise ValueError("num_nodes must be at least 2 (DEPOT + 1 stop)")

    rng = random.Random(seed)
    graph = RoadGraph(directed=False)

    depot = DeliveryPoint("DEPOT", "Central Dispatch Hub", 50.0, 50.0, is_depot=True)
    graph.add_node(depot)

    delivery_ids: List[str] = []
    for idx in range(1, num_nodes):
        node_id = f"D{idx}"
        delivery_ids.append(node_id)
        graph.add_node(
            DeliveryPoint(
                node_id=node_id,
                name=f"Delivery Zone {idx}",
                x=round(rng.uniform(5.0, 95.0), 2),
                y=round(rng.uniform(5.0, 95.0), 2),
                is_depot=False,
            )
        )

    all_ids = ["DEPOT"] + delivery_ids

    def euclid(a: str, b: str) -> float:
        pa, pb = graph.nodes[a], graph.nodes[b]
        base = math.hypot(pa.x - pb.x, pa.y - pb.y)
        # Road factor >= 1.0 simulates real street curvature.
        return round(max(0.5, base * rng.uniform(1.0, 1.25)), 2)

    # 1. Build a connected spanning tree so every node is reachable from DEPOT.
    for idx in range(1, len(all_ids)):
        parent = all_ids[rng.randrange(0, idx)]
        curr = all_ids[idx]
        graph.add_edge(parent, curr, euclid(parent, curr))

    # 2. Connect each node to its 2 nearest Euclidean neighbors for realistic cycles.
    for u in all_ids:
        pu = graph.nodes[u]
        nearest = sorted(
            (v for v in all_ids if v != u),
            key=lambda v: math.hypot(pu.x - graph.nodes[v].x, pu.y - graph.nodes[v].y),
        )[:2]
        for v in nearest:
            graph.add_edge(u, v, euclid(u, v))

    # 3. Generate parcels targeting delivery points.
    max_single_weight = max(2, min(15, vehicle_capacity // 3))
    parcels: List[Parcel] = []
    for idx in range(1, num_parcels + 1):
        weight = rng.randint(1, max_single_weight)
        priority = rng.randint(1, 5)
        deadline = rng.randint(1, 12)
        # Utility correlates with priority, urgency, and weight + random variance.
        urgency_bonus = (13 - deadline) * 3
        value = weight * (4 + priority * 2) + urgency_bonus + rng.randint(0, 12)
        parcels.append(
            Parcel(
                parcel_id=f"P{idx:03d}",
                destination_id=rng.choice(delivery_ids),
                weight=weight,
                priority=priority,
                deadline=deadline,
                value=value,
            )
        )

    return dataset_name, vehicle_capacity, graph, parcels


def materialize_standard_datasets(data_dir: str | Path = "data") -> None:
    """Write small, medium, and large benchmark scenarios to JSON files."""
    base = Path(data_dir)
    scenarios = [
        ("small_dataset.json", build_small_scenario()),
        (
            "medium_dataset.json",
            generate_synthetic_scenario(
                "Medium Metro Network (40 parcels, 20 nodes)",
                num_parcels=40,
                num_nodes=20,
                vehicle_capacity=60,
                seed=101,
            ),
        ),
        (
            "large_dataset.json",
            generate_synthetic_scenario(
                "Large Regional Hub (200 parcels, 60 nodes)",
                num_parcels=200,
                num_nodes=60,
                vehicle_capacity=150,
                seed=202,
            ),
        ),
    ]

    for filename, (name, cap, graph, parcels) in scenarios:
        save_scenario_to_json(base / filename, name, cap, graph, parcels)
