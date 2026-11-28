# Phase 1: Courier Problem Design and Planning

## 1. Problem Statement
An urban courier dispatch center operates a single delivery vehicle with finite weight capacity $W$ (in kg) stationed at a central `DEPOT`. Given:
- A set of $n$ pending parcels $P = \{p_1, p_2, \dots, p_n\}$, each with weight, priority, delivery deadline, utility value, and target delivery point.
- A weighted city road network $G = (V, E, w)$ connecting the `DEPOT`, intermediate road junctions, and customer delivery points.

The Intelligent Courier Planning System must determine:
1. **Dispatch Prioritization**: An ordering of all pending parcels based on urgency (earliest deadline first, breaking ties by highest priority).
2. **Optimized Single-Trip Packing Plan**: A subset $S \subseteq P$ maximizing total delivery utility $\sum_{p \in S} \text{value}(p)$ subject to $\sum_{p \in S} \text{weight}(p) \le W$.
3. **Ordered Delivery Route**: A closed tour starting and ending at `DEPOT` that visits every unique destination required by $S$ along road-network shortest paths while minimizing total travel distance.

---

## 2. Data Design

### 2.1 Parcel Attributes (`Parcel`)
| Attribute | Type | Constraints | Purpose |
| :--- | :--- | :--- | :--- |
| `parcel_id` | `str` | Unique | Deterministic identification & tie-breaking |
| `destination_id` | `str` | Must exist in $V$ | Links parcel to graph node |
| `weight` | `int` | $\ge 1$ kg | Capacity constraint in 0/1 Knapsack DP |
| `priority` | `int` | $1 \dots 5$ (5 = highest) | Secondary sort criterion |
| `deadline` | `int` | $\ge 1$ hour | Primary sort criterion (Earliest Deadline First) |
| `value` | `int` | $\ge 0$ | Objective reward maximized by Knapsack DP |

### 2.2 Delivery Points & Graph Format (`DeliveryPoint`, `RoadGraph`)
- **Nodes ($V$)**: Each node stores `node_id`, `name`, 2D map coordinates `(x, y)`, and `is_depot` flag.
- **Graph Representation**: **Weighted Adjacency List** (`dict[str, list[tuple[str, float]]]`).
  - *Why adjacency list over adjacency matrix?* Urban road networks are sparse ($E = O(V)$). An adjacency list uses $O(V + E)$ memory instead of $O(V^2)$ and allows Dijkstra's Algorithm with a binary min-heap to run in $O((V + E)\log V)$ time.
  - Non-negative road distances (km) satisfy Dijkstra's greedy relaxation invariant.

---

## 3. End-to-End Pipeline Architecture

```mermaid
flowchart LR
    A["Input: Parcels P, Capacity W, Road Graph G"] --> B["Phase 2A: Merge Sort<br/>Order by (deadline, -priority, id)"]
    B --> C["Phase 2B: 0/1 Knapsack DP<br/>Select max-value subset S with weight <= W"]
    C --> D["Extract Unique Delivery Stops V_req"]
    D --> E["Phase 3A: Dijkstra's Algorithm<br/>Shortest paths among DEPOT U V_req"]
    E --> F["Phase 3B: Nearest-Neighbor TSP<br/>Closed route tour + leg expansion"]
    F --> G["Phase 4 & 5: Timings, Charts, Output Trace"]
```

---

## 4. Algorithm Selection & Justification

| Stage | Selected Algorithm | Time Complexity | Space Complexity | Why This Technique Fits |
| :--- | :--- | :--- | :--- | :--- |
| **Parcel Prioritization** | **Merge Sort** | $O(n \log n)$ worst-case | $O(n)$ | Guaranteed $O(n \log n)$ (avoids Quick Sort's $O(n^2)$ worst case) and **stable**, preserving relative order on equal deadlines/priorities. |
| **Box Filling / Packing** | **0/1 Knapsack (2D DP)** | $O(n \cdot W)$ | $O(n \cdot W)$ | Parcels are indivisible (0 or 1); greedy weight/value ratios fail on 0/1 inputs, whereas 2D DP finds the **exact global optimum** and enables DP-table backtracking. |
| **Point-to-Point Routing** | **Dijkstra's Algorithm (`heapq`)** | $O(k \cdot (V + E) \log V)$ for $k$ stops | $O(V + E)$ | Finds exact shortest road paths between `DEPOT` and all $k$ selected stops on graphs with non-negative road distances. |
| **Tour Ordering** | **Nearest-Neighbor TSP Approximation** | $O(k^2)$ | $O(k^2)$ | Exact Metric TSP is NP-hard ($O(k^2 2^k)$ Held-Karp); Nearest-Neighbor delivers a fast, deterministic polynomial-time tour suitable for real-time courier dispatch. |
