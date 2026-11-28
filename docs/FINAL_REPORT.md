# Phase 5: Final Report & Demonstration — Intelligent Courier Planning System

## 1. Executive Summary
This project implements an end-to-end **Intelligent Courier Planning System** in pure Python (standard library only, Python 3.13) integrating four core algorithmic paradigms covered in the course:
1. **Sorting (Phase 2A)**: Stable **Merge Sort** ($O(n \log n)$) prioritizing parcels by delivery deadline, priority tier, and parcel ID.
2. **Dynamic Programming (Phase 2B)**: **0/1 Knapsack DP** ($O(nW)$) with full DP table capture and backtracking to select the maximum-utility parcel batch within vehicle weight capacity.
3. **Graph Shortest Paths (Phase 3A)**: **Dijkstra's Algorithm** ($O((V + E)\log V)$ via `heapq`) over a weighted adjacency-list road network.
4. **Approximation Algorithms (Phase 3B)**: **Nearest-Neighbor TSP** ($O(k^2)$) constructing a closed delivery route expanded to exact road-level legs.

---

## 2. Walkthrough of Working System Results (Small Curated Scenario)
Running `python main.py --dataset small` executes the full pipeline on the curated 8-parcel, 7-node urban road network (`capacity = 15 kg`).

### 2.1 Phase 1 & Phase 2 Results (Sorting + 0/1 Knapsack DP)
- **Merge Sort** prioritizes urgent parcels (`deadline = 1` first: `P003`, `P008`), followed by `deadline = 2` (`P002`, `P006` — preserving stability when deadline & priority tie), and so on.
- **0/1 Knapsack DP** inspects all $2^8$ combinations implicitly via the $9 \times 16$ DP table and selects:
  - `P003` (`D3`, 5 kg, value 60)
  - `P002` (`D1`, 4 kg, value 42)
  - `P006` (`D2`, 4 kg, value 39)
  - `P007` (`D3`, 2 kg, value 22)
- **Result**: Total weight = **15 / 15 kg (100.0% capacity utilization)** and **Total Utility = 163** (strictly outperforming a greedy value-first pick of `P008 + P003 + P007`, which only yields utility 152).
- **Unique Delivery Stops Required**: `D1`, `D2`, `D3` (note that `P003` and `P007` consolidate onto stop `D3`).

### 2.2 Phase 3 Results (Dijkstra + Nearest-Neighbor TSP)
- **Dijkstra's Algorithm** computes exact shortest road distances among `{DEPOT, D1, D2, D3}`:
  - Notably, the direct road `DEPOT -> D3` has weight `9.00 km`, but Dijkstra discovers the faster route **`DEPOT -> J1 -> D3` = `5.50 km`**.
- **Nearest-Neighbor TSP** builds the tour starting from `DEPOT`:
  1. From `DEPOT`: nearest stop is `D1` (`4.20 km`) vs `D3` (`5.50 km`) vs `D2` (`6.90 km`) -> visits **`D1`**.
  2. From `D1`: nearest unvisited is `D2` (`3.80 km`) vs `D3` (`6.10 km`) -> visits **`D2`**.
  3. From `D2`: last unvisited is `D3` (`2.70 km`) -> visits **`D3`**.
  4. Return to `DEPOT` via shortest path `D3 -> J1 -> DEPOT` (`5.50 km`).
- **Final Stop Sequence**: `DEPOT -> D1 -> D2 -> D3 -> DEPOT`
- **Full Road Path**: `DEPOT -> D1 -> D2 -> D3 -> J1 -> DEPOT`
- **Total Route Distance**: **16.20 km**

---

## 3. Verified Output Trace (Small Dataset)

```text
[PHASE 2] Optimal Single-Trip Packing Plan (4 selected / 4 deferred):
ID     | Dest   | Wt(kg) | Prio | Deadln(h) | Value
---------------------------------------------------
P003   | D3     |      5 |    5 |         1 |    60
P002   | D1     |      4 |    4 |         2 |    42
P006   | D2     |      4 |    4 |         2 |    39
P007   | D3     |      2 |    3 |         3 |    22
  Total Weight     : 15 / 15 kg (100.0% utilized)
  Total Utility    : 163
  Required Stops   : D3, D1, D2

[PHASE 3] Final Ordered Delivery Route (Nearest-Neighbor TSP):
  Stop Sequence    : DEPOT -> D1 -> D2 -> D3 -> DEPOT
  Full Road Path   : DEPOT -> D1 -> D2 -> D3 -> J1 -> DEPOT
  Total Route Dist : 16.20 km
```

Full saved output traces and visualizations:
- Small trace: [`outputs/demo_trace_small.txt`](../outputs/demo_trace_small.txt)
- Medium trace (`n=40, V=20`): [`outputs/demo_trace_medium.txt`](../outputs/demo_trace_medium.txt)
- Large trace (`n=200, V=60`): [`outputs/demo_trace_large.txt`](../outputs/demo_trace_large.txt)
- Route map SVG: [`outputs/route_map_small.svg`](../outputs/route_map_small.svg)
- Scaling runtime chart SVG: [`outputs/runtime_chart.svg`](../outputs/runtime_chart.svg)

---

## 4. Phase 4 Performance & Verification Summary
- **Unit & Integration Tests**: `python -m unittest discover -s tests -v` — **8 / 8 tests passed** (`0.052s`).
- **Scaling Benchmark**: Tested across 6 dataset scales from `Tiny (n=10, V=8, W=20)` (`0.4783 ms`) up to `XLarge (n=500, V=90, W=320)` (`85.4497 ms`), confirming that Dijkstra ($O(k(V+E)\log V)$) and 0/1 Knapsack DP ($O(nW)$) dominate runtime at scale, and documenting concrete optimizations (2-opt TSP refinement, DP weight GCD scaling, and APSP/A\* caching).
