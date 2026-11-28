# Intelligent Courier Planning System (AAD Capstone)

A modular, pure-Python prototype that generates an **optimized single-trip parcel packing plan** and an **ordered road-level delivery route** by integrating:
- **Merge Sort** (stable $O(n \log n)$ parcel prioritization)
- **0/1 Knapsack Dynamic Programming** ($O(nW)$ optimal packing + DP table backtracking)
- **Dijkstra's Algorithm** ($O((V + E)\log V)$ shortest paths on an adjacency-list road graph)
- **Nearest-Neighbor TSP Approximation** ($O(k^2)$ closed delivery tour construction)

---

## Rubric Mapping (All 5 Phases — 100 Marks)

| Phase | Title | Implementation & Documentation |
| :--- | :--- | :--- |
| **Phase 1** | Courier Problem Design and Planning | [`docs/PHASE1_DESIGN.md`](docs/PHASE1_DESIGN.md), [`src/models.py`](src/models.py), [`src/graph.py`](src/graph.py) |
| **Phase 2** | Package Prioritization and Box Filling | [`src/sorting.py`](src/sorting.py), [`src/knapsack.py`](src/knapsack.py) |
| **Phase 3** | Route Maker and Graph Processing | [`src/routing.py`](src/routing.py), [`src/planner.py`](src/planner.py) |
| **Phase 4** | Performance Testing and Optimization | [`src/datasets.py`](src/datasets.py), [`src/benchmark.py`](src/benchmark.py), [`src/charts.py`](src/charts.py), [`tests/test_courier_system.py`](tests/test_courier_system.py), [`docs/PHASE4_PERFORMANCE_AND_OPTIMIZATION.md`](docs/PHASE4_PERFORMANCE_AND_OPTIMIZATION.md) |
| **Phase 5** | Final Report and Demonstration | [`main.py`](main.py), [`docs/FINAL_REPORT.md`](docs/FINAL_REPORT.md), [`outputs/`](outputs/) |

---

## Quick Start

Requires **Python 3.10+** (zero third-party dependencies).

```bash
# 1. Run all unit & integration tests
python -m unittest discover -s tests -v

# 2. Run the curated small dataset with full DP table & shortest-path matrix
python main.py --dataset small

# 3. Run medium or large datasets (or custom JSON input)
python main.py --dataset medium
python main.py --dataset large
python main.py --input data/small_dataset.json

# 4. Run Phase 4 multi-size benchmarks & regenerate SVG charts
python main.py --benchmark

# 5. Generate all datasets, output traces, SVG route map, and scaling chart
python main.py --all
```

---

## Project Structure

```text
cap aad/
├── data/                         # Generated JSON scenarios (small, medium, large)
├── docs/
│   ├── PHASE1_DESIGN.md          # Problem design, data models, architecture diagram
│   ├── PHASE4_PERFORMANCE_AND_OPTIMIZATION.md
│   └── FINAL_REPORT.md           # Complete Phase 5 report & result explanation
├── outputs/
│   ├── demo_trace_small.txt      # Full step-by-step output trace + DP table
│   ├── demo_trace_medium.txt     # Medium scenario output trace
│   ├── demo_trace_large.txt      # Large scenario output trace
│   ├── benchmark_metrics.csv     # Multi-size timing metrics (CSV & JSON)
│   ├── benchmark_metrics.json
│   ├── runtime_chart.svg         # Pure-Python SVG scaling chart
│   └── route_map_small.svg       # Pure-Python SVG road graph + TSP route visual
├── src/
│   ├── __init__.py
│   ├── models.py                 # Parcel, DeliveryPoint, PackingPlan, RoutePlan
│   ├── graph.py                  # Weighted Adjacency-List RoadGraph + JSON I/O
│   ├── sorting.py                # Merge Sort parcel prioritization
│   ├── knapsack.py               # 0/1 Knapsack DP + table formatting
│   ├── routing.py                # Dijkstra's Algorithm + Nearest-Neighbor TSP
│   ├── planner.py                # End-to-end orchestrator + perf_counter timings
│   ├── datasets.py               # Small curated & synthetic scenario generators
│   ├── charts.py                 # Pure-Python SVG chart & route visualizer
│   └── benchmark.py              # Scaling benchmark runner
├── tests/
│   └── test_courier_system.py    # Automated unit & integration tests
└── main.py                       # CLI entry point
```
