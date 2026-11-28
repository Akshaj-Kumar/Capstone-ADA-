"""Phase 4: Multi-size performance benchmarking and scaling comparison.

Evaluates Merge Sort, 0/1 Knapsack DP, Dijkstra's Algorithm, and Nearest-Neighbor
TSP across progressively larger datasets, exporting CSV, JSON, formatted tables,
and a pure-Python SVG runtime scaling chart.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Dict, List

from src.charts import write_runtime_chart_svg
from src.datasets import generate_synthetic_scenario
from src.planner import plan_courier_delivery

BENCHMARK_CONFIGS = [
    ("Tiny", 10, 8, 20),
    ("Small", 25, 14, 40),
    ("Medium", 50, 22, 75),
    ("Medium+", 100, 35, 120),
    ("Large", 250, 60, 200),
    ("XLarge", 500, 90, 320),
]


def run_scaling_benchmark(
    repeats: int = 3,
    output_dir: str | Path = "outputs",
) -> List[Dict[str, float | int | str]]:
    """Run scaling experiments across 6 input sizes and save metrics + runtime chart.

    Each configuration runs `repeats` times and records the median runtime per step
    to eliminate OS scheduling noise.
    """
    records: List[Dict[str, float | int | str]] = []

    for idx, (label, num_parcels, num_nodes, capacity) in enumerate(BENCHMARK_CONFIGS):
        name, cap, graph, parcels = generate_synthetic_scenario(
            dataset_name=f"{label} Benchmark",
            num_parcels=num_parcels,
            num_nodes=num_nodes,
            vehicle_capacity=capacity,
            seed=500 + idx,
        )

        sort_runs: List[float] = []
        dp_runs: List[float] = []
        dijkstra_runs: List[float] = []
        tsp_runs: List[float] = []
        total_runs: List[float] = []
        last_result = None

        for _ in range(repeats):
            res = plan_courier_delivery(
                dataset_name=name,
                graph=graph,
                parcels=parcels,
                vehicle_capacity=cap,
                retain_dp_table=False,
            )
            sort_runs.append(res.timings.sorting_ms)
            dp_runs.append(res.timings.knapsack_ms)
            dijkstra_runs.append(res.timings.dijkstra_ms)
            tsp_runs.append(res.timings.tsp_ms)
            total_runs.append(res.timings.total_ms)
            last_result = res

        def median(vals: List[float]) -> float:
            s = sorted(vals)
            return s[len(s) // 2]

        assert last_result is not None
        records.append(
            {
                "label": label,
                "num_parcels": num_parcels,
                "num_nodes": graph.num_vertices,
                "num_edges": graph.num_edges,
                "capacity": cap,
                "selected_parcels": len(last_result.packing_plan.selected_parcels),
                "active_stops": len(last_result.packing_plan.required_stops),
                "route_distance_km": round(last_result.route_plan.total_distance, 2),
                "sorting_ms": round(median(sort_runs), 4),
                "knapsack_ms": round(median(dp_runs), 4),
                "dijkstra_ms": round(median(dijkstra_runs), 4),
                "tsp_ms": round(median(tsp_runs), 4),
                "total_ms": round(median(total_runs), 4),
            }
        )

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    # Export CSV
    csv_path = out_path / "benchmark_metrics.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(records[0].keys()))
        writer.writeheader()
        writer.writerows(records)

    # Export JSON
    (out_path / "benchmark_metrics.json").write_text(
        json.dumps(records, indent=2), encoding="utf-8"
    )

    # Export SVG chart
    write_runtime_chart_svg(records, out_path / "runtime_chart.svg")
    return records


def format_benchmark_table(records: List[Dict[str, float | int | str]]) -> str:
    """Format benchmark scaling metrics into an aligned comparison table."""
    header = (
        f"{'Scale':<8} | {'n':>4} | {'V':>3} | {'W':>4} | "
        f"{'Sort(ms)':>9} | {'DP(ms)':>9} | {'Dijk(ms)':>9} | {'TSP(ms)':>8} | {'Total(ms)':>10} | {'Stops':>5}"
    )
    sep = "-" * len(header)
    lines = [header, sep]
    for r in records:
        lines.append(
            f"{str(r['label']):<8} | {int(r['num_parcels']):>4} | {int(r['num_nodes']):>3} | {int(r['capacity']):>4} | "
            f"{float(r['sorting_ms']):>9.4f} | {float(r['knapsack_ms']):>9.4f} | "
            f"{float(r['dijkstra_ms']):>9.4f} | {float(r['tsp_ms']):>8.4f} | "
            f"{float(r['total_ms']):>10.4f} | {int(r['active_stops']):>5}"
        )
    return "\n".join(lines)
