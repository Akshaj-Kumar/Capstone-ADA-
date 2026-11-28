"""Command-line entry point for the Intelligent Courier Planning System.

Usage examples:
    python main.py --dataset small
    python main.py --dataset medium
    python main.py --dataset large
    python main.py --benchmark
    python main.py --all
    python main.py --input data/small_dataset.json
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List

from src.benchmark import format_benchmark_table, run_scaling_benchmark
from src.charts import write_route_map_svg
from src.datasets import build_small_scenario, generate_synthetic_scenario, materialize_standard_datasets
from src.graph import RoadGraph, load_scenario_from_json
from src.knapsack import format_dp_table
from src.models import CourierPlanResult, Parcel
from src.planner import plan_courier_delivery
from src.routing import format_shortest_path_matrix


def format_parcel_table(parcels: List[Parcel], max_rows: int = 25) -> str:
    """Render a concise aligned table of Parcel records."""
    header = f"{'ID':<6} | {'Dest':<6} | {'Wt(kg)':>6} | {'Prio':>4} | {'Deadln(h)':>9} | {'Value':>5}"
    sep = "-" * len(header)
    lines = [header, sep]

    shown = parcels[:max_rows]
    for p in shown:
        lines.append(
            f"{p.parcel_id:<6} | {p.destination_id:<6} | {p.weight:>6} | {p.priority:>4} | {p.deadline:>9} | {p.value:>5}"
        )
    if len(parcels) > max_rows:
        lines.append(f"... ({len(parcels) - max_rows} additional parcels omitted)")
    return "\n".join(lines)


def format_plan_report(result: CourierPlanResult, graph: RoadGraph) -> str:
    """Build a structured multi-phase execution trace suitable for submission evidence."""
    p2 = result.packing_plan
    p3 = result.route_plan
    t = result.timings

    sections: List[str] = []
    sections.append("=" * 78)
    sections.append(f"INTELLIGENT COURIER PLANNING SYSTEM — {result.dataset_name}")
    sections.append("=" * 78)

    # Phase 1 Summary
    sections.append("\n[PHASE 1] Problem & Road Graph Summary")
    sections.append(f"  Depot Node       : {result.depot_id}")
    sections.append(f"  Graph Scale      : {graph.num_vertices} vertices, {graph.num_edges} edges (Adjacency List)")
    sections.append(f"  Pending Parcels  : {len(p2.sorted_parcels)}")
    sections.append(f"  Vehicle Capacity : {p2.capacity} kg")
    sections.append("\nRoad Network Adjacency List:")
    sections.append(graph.format_adjacency_list(max_nodes=12))

    # Phase 2 Summary
    sections.append("\n[PHASE 2] Package Prioritization (Merge Sort) & Box Filling (0/1 Knapsack DP)")
    sections.append("Sorted Parcels (Order: earliest deadline -> highest priority -> ID):")
    sections.append(format_parcel_table(p2.sorted_parcels, max_rows=20))

    if p2.dp_table is not None:
        sections.append("\n0/1 Knapsack DP Table Evidence:")
        sections.append(format_dp_table(p2.dp_table, p2.sorted_parcels, max_rows=15, max_cols=20))

    sections.append(
        f"\nOptimal Single-Trip Packing Plan ({len(p2.selected_parcels)} selected / "
        f"{len(p2.rejected_parcels)} deferred):"
    )
    sections.append(format_parcel_table(p2.selected_parcels, max_rows=25))
    sections.append(
        f"  Total Weight     : {p2.total_weight} / {p2.capacity} kg ({p2.utilization_pct:.1f}% utilized)"
    )
    sections.append(f"  Total Utility    : {p2.total_value}")
    sections.append(f"  Required Stops   : {', '.join(p2.required_stops) if p2.required_stops else '(none)'}")

    # Phase 3 Summary
    sections.append("\n[PHASE 3] Route Maker (Dijkstra Shortest Paths + Nearest-Neighbor TSP)")
    active_stops = [p3.depot_id] + [s for s in p2.required_stops if s != p3.depot_id]
    sections.append("Dijkstra Shortest-Path Distance Matrix (km):")
    sections.append(format_shortest_path_matrix(active_stops, p3.shortest_path_matrix, max_stops=10))

    sections.append("\nFinal Ordered Delivery Route (Nearest-Neighbor TSP):")
    sections.append(f"  Stop Sequence    : {' -> '.join(p3.stop_sequence)}")
    sections.append(f"  Full Road Path   : {' -> '.join(p3.full_road_path)}")
    sections.append(f"  Total Route Dist : {p3.total_distance:.2f} km")
    sections.append("\nLeg-by-Leg Shortest-Path Breakdown:")
    for idx, leg in enumerate(p3.legs, start=1):
        sections.append(
            f"  Leg {idx:>2}: {leg.from_stop:<6} -> {leg.to_stop:<6} | "
            f"{leg.distance:>6.2f} km | road: {' -> '.join(leg.road_path)}"
        )

    # Phase 4 Timing Summary
    sections.append("\n[PHASE 4] Step Runtime Breakdown")
    sections.append(f"  1. Merge Sort (Prioritization) : {t.sorting_ms:8.4f} ms")
    sections.append(f"  2. 0/1 Knapsack DP (Packing)   : {t.knapsack_ms:8.4f} ms")
    sections.append(f"  3. Dijkstra (Shortest Paths)   : {t.dijkstra_ms:8.4f} ms")
    sections.append(f"  4. Nearest-Neighbor TSP        : {t.tsp_ms:8.4f} ms")
    sections.append(f"  ----------------------------------------------")
    sections.append(f"  Total Pipeline Runtime         : {t.total_ms:8.4f} ms")
    sections.append("=" * 78)
    return "\n".join(sections)


def load_preset(preset: str) -> tuple[str, int, RoadGraph, List[Parcel]]:
    """Load one of the built-in presets (small, medium, large)."""
    if preset == "small":
        return build_small_scenario()
    if preset == "medium":
        return generate_synthetic_scenario(
            "Medium Metro Network (40 parcels, 20 nodes)",
            num_parcels=40,
            num_nodes=20,
            vehicle_capacity=60,
            seed=101,
        )
    if preset == "large":
        return generate_synthetic_scenario(
            "Large Regional Hub (200 parcels, 60 nodes)",
            num_parcels=200,
            num_nodes=60,
            vehicle_capacity=150,
            seed=202,
        )
    raise ValueError(f"Unknown dataset preset: {preset}")


def run_all_evidence(output_dir: str | Path = "outputs") -> None:
    """Materialize datasets, run small/medium/large traces, benchmarks, and SVGs."""
    materialize_standard_datasets("data")
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)

    for preset in ("small", "medium", "large"):
        name, cap, graph, parcels = load_preset(preset)
        res = plan_courier_delivery(
            dataset_name=name,
            graph=graph,
            parcels=parcels,
            vehicle_capacity=cap,
            retain_dp_table=(preset == "small"),
        )
        report = format_plan_report(res, graph)
        (out / f"demo_trace_{preset}.txt").write_text(report, encoding="utf-8")
        if preset == "small":
            write_route_map_svg(
                graph=graph,
                route_plan=res.route_plan,
                title="Small Curated City — Optimal Packing & Nearest-Neighbor TSP Route",
                output_path=out / "route_map_small.svg",
            )
            print(report)

    records = run_scaling_benchmark(repeats=3, output_dir=out)
    bench_table = format_benchmark_table(records)
    (out / "benchmark_table.txt").write_text(bench_table + "\n", encoding="utf-8")
    print("\n[PHASE 4] Multi-Size Scaling Benchmark Results:")
    print(bench_table)
    print(f"\nSaved traces, metrics, and SVG visualizations to: {out.resolve()}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Intelligent Courier Planning System (Sorting + 0/1 Knapsack DP + Dijkstra + TSP)"
    )
    parser.add_argument(
        "--dataset",
        choices=["small", "medium", "large"],
        default="small",
        help="Preset dataset size to run (default: small).",
    )
    parser.add_argument(
        "--input",
        type=str,
        default=None,
        help="Optional path to a JSON scenario file.",
    )
    parser.add_argument(
        "--benchmark",
        action="store_true",
        help="Run Phase 4 multi-size scaling benchmark and generate runtime_chart.svg.",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Generate datasets, run all preset traces, benchmarks, and SVG charts.",
    )
    args = parser.parse_args()

    if args.all:
        run_all_evidence()
        return

    if args.benchmark:
        records = run_scaling_benchmark(repeats=3, output_dir="outputs")
        print(format_benchmark_table(records))
        return

    if args.input:
        name, cap, graph, parcels = load_scenario_from_json(args.input)
    else:
        name, cap, graph, parcels = load_preset(args.dataset)

    res = plan_courier_delivery(
        dataset_name=name,
        graph=graph,
        parcels=parcels,
        vehicle_capacity=cap,
        retain_dp_table=True,
    )
    print(format_plan_report(res, graph))


if __name__ == "__main__":
    main()
