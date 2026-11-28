"""Core data models for the Intelligent Courier Planning System.

Defines strongly typed dataclasses representing parcels, delivery points,
packing plans, shortest-path results, TSP route legs, and timing metrics.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class Parcel:
    """Represents a single courier parcel awaiting dispatch.

    Attributes:
        parcel_id: Unique identifier (e.g., "P001").
        destination_id: ID of the target DeliveryPoint node in the graph.
        weight: Integer parcel weight in kilograms (must be >= 1 for DP table indexing).
        priority: Business priority tier (1 = lowest, 5 = highest).
        deadline: Delivery deadline in hours from dispatch (smaller = more urgent).
        value: Reward / utility score maximized by 0/1 Knapsack DP.
    """

    parcel_id: str
    destination_id: str
    weight: int
    priority: int
    deadline: int
    value: int

    def __post_init__(self) -> None:
        if self.weight <= 0:
            raise ValueError(f"Parcel {self.parcel_id}: weight must be positive, got {self.weight}")
        if not (1 <= self.priority <= 5):
            raise ValueError(f"Parcel {self.parcel_id}: priority must be in 1..5, got {self.priority}")
        if self.deadline <= 0:
            raise ValueError(f"Parcel {self.parcel_id}: deadline must be positive, got {self.deadline}")
        if self.value < 0:
            raise ValueError(f"Parcel {self.parcel_id}: value cannot be negative, got {self.value}")


@dataclass(frozen=True)
class DeliveryPoint:
    """Represents a node (depot, intermediate junction, or customer stop) in the road network.

    Attributes:
        node_id: Unique node identifier (e.g., "DEPOT", "D1", "J2").
        name: Human-readable location label.
        x: X-coordinate on a 2D map grid (used for visualization and synthetic networks).
        y: Y-coordinate on a 2D map grid.
        is_depot: True if this node is the central courier dispatch hub.
    """

    node_id: str
    name: str
    x: float
    y: float
    is_depot: bool = False


@dataclass
class PackingPlan:
    """Output of Phase 2 (Sorting + 0/1 Knapsack Dynamic Programming).

    Attributes:
        sorted_parcels: All candidate parcels after Merge Sort prioritization.
        selected_parcels: Optimal subset chosen for one trip within vehicle capacity.
        rejected_parcels: Candidate parcels left for subsequent trips.
        capacity: Maximum vehicle weight capacity (kg).
        total_weight: Combined weight of selected parcels (kg).
        total_value: Maximum achievable utility value found by DP.
        dp_table: Full 2D DP table (optional for large runs to bound memory if disabled).
        required_stops: Ordered list of unique destination node IDs for selected parcels.
    """

    sorted_parcels: List[Parcel]
    selected_parcels: List[Parcel]
    rejected_parcels: List[Parcel]
    capacity: int
    total_weight: int
    total_value: int
    dp_table: Optional[List[List[int]]] = None
    required_stops: List[str] = field(default_factory=list)

    @property
    def utilization_pct(self) -> float:
        """Percentage of vehicle weight capacity utilized."""
        if self.capacity <= 0:
            return 0.0
        return (self.total_weight / self.capacity) * 100.0


@dataclass(frozen=True)
class ShortestPathResult:
    """Shortest path between two nodes computed via Dijkstra's Algorithm."""

    source: str
    target: str
    distance: float
    path: List[str]


@dataclass(frozen=True)
class RouteLeg:
    """Single leg between consecutive delivery stops in the TSP tour."""

    from_stop: str
    to_stop: str
    distance: float
    road_path: List[str]


@dataclass
class RoutePlan:
    """Output of Phase 3 (Dijkstra Shortest Paths + Nearest-Neighbor TSP).

    Attributes:
        depot_id: Starting and ending depot node ID.
        stop_sequence: High-level TSP tour of delivery stops (starts and ends at depot).
        legs: Detailed leg-by-leg shortest paths expanding each TSP edge.
        full_road_path: Flattened node-by-node road sequence across the entire tour.
        total_distance: Total route length in km (sum of leg distances).
        shortest_path_matrix: All-pairs shortest distances among {depot} U required_stops.
        shortest_paths: Detailed ShortestPathResult keyed by (u, v).
    """

    depot_id: str
    stop_sequence: List[str]
    legs: List[RouteLeg]
    full_road_path: List[str]
    total_distance: float
    shortest_path_matrix: Dict[str, Dict[str, float]]
    shortest_paths: Dict[Tuple[str, str], ShortestPathResult]


@dataclass(frozen=True)
class StepTimings:
    """High-resolution wall-clock runtime (in milliseconds) for each major step."""

    sorting_ms: float
    knapsack_ms: float
    dijkstra_ms: float
    tsp_ms: float
    total_ms: float


@dataclass
class CourierPlanResult:
    """Complete end-to-end result combining Phase 2, Phase 3, and Phase 4 timings."""

    dataset_name: str
    depot_id: str
    packing_plan: PackingPlan
    route_plan: RoutePlan
    timings: StepTimings
