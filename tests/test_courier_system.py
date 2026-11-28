"""Unit and integration tests for the Intelligent Courier Planning System."""

from __future__ import annotations

import itertools
import unittest

from src.datasets import build_small_scenario, generate_synthetic_scenario
from src.graph import RoadGraph
from src.knapsack import solve_knapsack_dp
from src.models import DeliveryPoint, Parcel
from src.planner import plan_courier_delivery
from src.routing import compute_all_stops_shortest_paths, dijkstra_single_source, nearest_neighbor_tsp
from src.sorting import merge_sort_parcels


class TestMergeSortParcels(unittest.TestCase):
    def test_empty_and_single(self) -> None:
        self.assertEqual(merge_sort_parcels([]), [])
        p = Parcel("P1", "D1", weight=2, priority=3, deadline=4, value=10)
        self.assertEqual(merge_sort_parcels([p]), [p])

    def test_ordering_deadline_priority_and_stability(self) -> None:
        p1 = Parcel("P2", "D1", weight=3, priority=4, deadline=2, value=20)
        p2 = Parcel("P1", "D2", weight=2, priority=5, deadline=2, value=30)
        p3 = Parcel("P3", "D3", weight=4, priority=3, deadline=1, value=25)
        p4 = Parcel("P4", "D4", weight=5, priority=4, deadline=2, value=15)

        # Custom key ignoring parcel_id to explicitly test Merge Sort stability on ties.
        sorted_custom = merge_sort_parcels(
            [p1, p2, p3, p4],
            key_fn=lambda p: (p.deadline, -p.priority, ""),
        )
        # Deadline 1 first (p3), then deadline 2 prio 5 (p2), then deadline 2 prio 4 keeping p1 before p4.
        self.assertEqual([p.parcel_id for p in sorted_custom], ["P3", "P1", "P2", "P4"])

        # Default key uses parcel_id as deterministic tie-breaker.
        sorted_default = merge_sort_parcels([p4, p1, p2, p3])
        self.assertEqual([p.parcel_id for p in sorted_default], ["P3", "P1", "P2", "P4"])


class TestKnapsackDP(unittest.TestCase):
    def test_exact_match_against_brute_force_on_small_dataset(self) -> None:
        _, capacity, _, parcels = build_small_scenario()
        sorted_parcels = merge_sort_parcels(parcels)
        plan = solve_knapsack_dp(sorted_parcels, capacity, retain_dp_table=True)

        # Brute-force verify true global optimum over all 2^8 subsets.
        best_val = 0
        for r in range(len(sorted_parcels) + 1):
            for subset in itertools.combinations(sorted_parcels, r):
                wt = sum(p.weight for p in subset)
                val = sum(p.value for p in subset)
                if wt <= capacity and val > best_val:
                    best_val = val

        self.assertEqual(plan.total_value, best_val)
        self.assertLessEqual(plan.total_weight, capacity)
        self.assertIsNotNone(plan.dp_table)
        self.assertEqual(plan.dp_table[-1][-1], best_val)

    def test_zero_capacity_and_overweight_items(self) -> None:
        parcels = [Parcel("P1", "D1", weight=10, priority=5, deadline=1, value=100)]
        plan_zero = solve_knapsack_dp(parcels, 0)
        self.assertEqual(plan_zero.selected_parcels, [])
        self.assertEqual(plan_zero.total_value, 0)

        plan_too_heavy = solve_knapsack_dp(parcels, 5)
        self.assertEqual(plan_too_heavy.selected_parcels, [])
        self.assertEqual(plan_too_heavy.total_weight, 0)


class TestDijkstraAndTSP(unittest.TestCase):
    def test_dijkstra_prefers_indirect_shortcut(self) -> None:
        _, _, graph, _ = build_small_scenario()
        distances, _ = dijkstra_single_source(graph, "DEPOT")
        # Direct edge DEPOT->D3 is 9.0, while DEPOT->J1->D3 is 2.5 + 3.0 = 5.5
        self.assertAlmostEqual(distances["D3"], 5.5)

        matrix, paths = compute_all_stops_shortest_paths(graph, ["DEPOT", "D3"])
        self.assertAlmostEqual(matrix["DEPOT"]["D3"], 5.5)
        self.assertEqual(paths[("DEPOT", "D3")].path, ["DEPOT", "J1", "D3"])

    def test_unreachable_node_raises(self) -> None:
        g = RoadGraph()
        g.add_node(DeliveryPoint("DEPOT", "Depot", 0, 0, is_depot=True))
        g.add_node(DeliveryPoint("ISLAND", "Isolated", 10, 10))
        with self.assertRaises(ValueError):
            compute_all_stops_shortest_paths(g, ["DEPOT", "ISLAND"])

    def test_tsp_visits_every_required_stop_once_and_closes_loop(self) -> None:
        _, _, graph, _ = build_small_scenario()
        stops = ["DEPOT", "D1", "D3", "D5"]
        matrix, paths = compute_all_stops_shortest_paths(graph, stops)
        route = nearest_neighbor_tsp("DEPOT", ["D1", "D3", "D5"], matrix, paths)

        self.assertEqual(route.stop_sequence[0], "DEPOT")
        self.assertEqual(route.stop_sequence[-1], "DEPOT")
        self.assertEqual(set(route.stop_sequence[1:-1]), {"D1", "D3", "D5"})
        self.assertEqual(len(route.stop_sequence), 5)
        self.assertAlmostEqual(route.total_distance, sum(leg.distance for leg in route.legs))


class TestEndToEndPipeline(unittest.TestCase):
    def test_small_medium_large_end_to_end(self) -> None:
        scenarios = [
            build_small_scenario(),
            generate_synthetic_scenario("Medium", 40, 20, 60, seed=101),
            generate_synthetic_scenario("Large", 200, 60, 150, seed=202),
        ]
        for name, cap, graph, parcels in scenarios:
            res = plan_courier_delivery(name, graph, parcels, cap, retain_dp_table=False)
            self.assertLessEqual(res.packing_plan.total_weight, cap)
            self.assertGreater(len(res.packing_plan.selected_parcels), 0)
            self.assertEqual(res.route_plan.stop_sequence[0], "DEPOT")
            self.assertEqual(res.route_plan.stop_sequence[-1], "DEPOT")
            for stop in res.packing_plan.required_stops:
                self.assertIn(stop, res.route_plan.stop_sequence)
            self.assertGreater(res.timings.total_ms, 0.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
