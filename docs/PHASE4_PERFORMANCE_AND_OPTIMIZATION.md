# Phase 4: Performance Testing and Optimization Analysis

## 1. Test Suite Coverage & Correctness Evidence
All automated unit and integration tests live in [`tests/test_courier_system.py`](../tests/test_courier_system.py) and verify:
1. **Merge Sort (`TestMergeSortParcels`)**: Empty/single-item edge cases, `(deadline, -priority, id)` ordering, and **stability** when parcels share identical deadlines and priorities.
2. **0/1 Knapsack DP (`TestKnapsackDP`)**: Exhaustive brute-force comparison over all $2^8 = 256$ subsets on the small curated dataset confirming exact global optimality (`total_value = 163`), plus zero-capacity and overweight-item edge cases.
3. **Dijkstra & Nearest-Neighbor TSP (`TestDijkstraAndTSP`)**: Indirect shortcut verification (`DEPOT -> J1 -> D3 = 5.50 km` beats direct `DEPOT -> D3 = 9.00 km`), unreachable-node error handling, and closed-tour validation (starts/ends at `DEPOT`, visits every required stop exactly once).
4. **End-to-End Integration (`TestEndToEndPipeline`)**: Verifies capacity compliance, stop coverage, and positive timings across Small (`n=8`), Medium (`n=40`), and Large (`n=200`) datasets.

---

## 2. Multi-Size Scaling Benchmark Results
Executed via `python main.py --benchmark` (median of 3 runs per scale using `time.perf_counter()`):

| Scale | Parcels ($n$) | Vertices ($V$) | Capacity ($W$) | Merge Sort (ms) | 0/1 Knapsack DP (ms) | Dijkstra (ms) | NN-TSP (ms) | Total (ms) | Active Stops ($k$) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Tiny** | 10 | 8 | 20 | 0.0360 | 0.0762 | 0.2906 | 0.0591 | 0.4783 | 5 |
| **Small** | 25 | 14 | 40 | 0.0999 | 0.3092 | 0.9002 | 0.1064 | 1.4482 | 10 |
| **Medium** | 50 | 22 | 75 | 0.1985 | 0.8737 | 1.4919 | 0.1184 | 2.6909 | 12 |
| **Medium+** | 100 | 35 | 120 | 0.4552 | 2.7615 | 4.8239 | 0.2703 | 8.5365 | 22 |
| **Large** | 250 | 60 | 200 | 1.0999 | 10.8528 | 13.1571 | 0.5180 | 25.6182 | 37 |
| **XLarge** | 500 | 90 | 320 | 2.5911 | 38.8817 | 42.1352 | 1.3751 | 85.4497 | 66 |

Visual scaling chart: [`outputs/runtime_chart.svg`](../outputs/runtime_chart.svg)

---

## 3. Comparison of Major Algorithmic Steps
1. **Dijkstra's Algorithm ($O(k(V + E)\log V)$) and 0/1 Knapsack DP ($O(n \cdot W)$) dominate total runtime**:
   - At `XLarge` ($n=500, V=90, W=320, k=66$ active stops), running all-stops Dijkstra (`42.1352 ms`, ~49.3%) and solving the $501 \times 321$ DP table (`38.8817 ms`, ~45.5%) together account for ~94.8% of total runtime (`85.4497 ms`).
   - From `Tiny` ($n \cdot W = 200$) to `XLarge` ($n \cdot W = 160{,}000$), DP runtime scales from `0.0762 ms` to `38.8817 ms`, confirming pseudo-polynomial $O(nW)$ growth.
2. **Merge Sort ($O(n \log n)$) and Nearest-Neighbor TSP ($O(k^2)$) remain lightweight**:
   - Combined, sorting (`2.5911 ms`) and NN-TSP (`1.3751 ms`) represent under 4.7% of total runtime even at 500 parcels and 66 delivery stops.

---

## 4. Suggested Improvements & Future Optimizations

| Component | Current Bottleneck | Recommended Optimization | Expected Impact |
| :--- | :--- | :--- | :--- |
| **0/1 Knapsack DP** | $O(n \cdot W)$ memory and loop overhead in pure Python | 1) Scale weights by their GCD to shrink $W$; 2) Use 1D DP when DP table isn't needed or **Meet-in-the-Middle** / **Branch-and-Bound** for large $W$; 3) Implement inner DP loop in NumPy/Cython. | Reduces memory from $O(nW)$ to $O(W)$ and speeds up large-$W$ packing by $10\times$–$50\times$. |
| **All-Stops Dijkstra** | Recomputing full shortest-path trees from scratch on every dispatch | Precompute and cache city-wide All-Pairs Shortest Paths (APSP) or use **A\* search** / **Contraction Hierarchies** when road topology is static. | Cuts per-dispatch routing latency from $O(k(V+E)\log V)$ to $O(1)$ lookups or fast A\* queries. |
| **Route Approximation** | Greedy Nearest-Neighbor TSP can make long "cross-town" final jumps | Apply **2-opt local search** post-processing (or **Christofides 1.5-approximation**) on the NN-TSP tour. | Typically reduces total route distance by 5%–15% in $O(k^2)$ per pass. |
| **Multi-Trip Dispatch** | Single-trip packing defers remaining parcels | Wrap the pipeline in a **multi-trip / multi-vehicle scheduler (VRPTW)** that dispatches deferred parcels in subsequent waves or parallel vans. | Ensures 100% parcel fulfillment while respecting hard delivery deadlines. |
