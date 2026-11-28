"""Phase 2B: Optimal Box Filling using 0/1 Knapsack Dynamic Programming.

Solves the single-trip parcel selection problem:
    maximize   sum(parcel.value for parcel in selected)
    subject to sum(parcel.weight for parcel in selected) <= capacity

Because parcels are indivisible, greedy fractional strategies can be suboptimal.
The 2D DP table dp[i][w] stores the maximum utility achievable using the first
i prioritized parcels within weight limit w, allowing exact backtracking.
"""

from __future__ import annotations

from typing import List

from src.models import PackingPlan, Parcel


def solve_knapsack_dp(
    sorted_parcels: List[Parcel],
    capacity: int,
    retain_dp_table: bool = True,
) -> PackingPlan:
    """Compute optimal single-trip parcel packing plan via 0/1 Knapsack DP.

    Time Complexity:  O(n * W) where n = len(sorted_parcels), W = capacity.
    Space Complexity: O(n * W) when retaining full 2D table for backtracking/evidence.

    Args:
        sorted_parcels: Parcels already ordered by Merge Sort priority/deadline.
        capacity: Maximum vehicle weight capacity in kg (>= 0).
        retain_dp_table: Whether to store the full 2D DP table on the returned PackingPlan.

    Returns:
        PackingPlan containing selected/rejected parcels, total weight/value,
        unique required delivery stops, and optional DP table evidence.
    """
    if capacity < 0:
        raise ValueError(f"Vehicle capacity cannot be negative, got {capacity}")

    n = len(sorted_parcels)
    if n == 0 or capacity == 0:
        return PackingPlan(
            sorted_parcels=list(sorted_parcels),
            selected_parcels=[],
            rejected_parcels=list(sorted_parcels),
            capacity=capacity,
            total_weight=0,
            total_value=0,
            dp_table=[[0] * (capacity + 1)] if retain_dp_table else None,
            required_stops=[],
        )

    # dp[i][w] = maximum utility using sorted_parcels[0..i-1] with capacity w.
    dp: List[List[int]] = [[0] * (capacity + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        parcel = sorted_parcels[i - 1]
        p_weight = parcel.weight
        p_value = parcel.value
        prev_row = dp[i - 1]
        curr_row = dp[i]

        for w in range(capacity + 1):
            if p_weight <= w:
                include_val = prev_row[w - p_weight] + p_value
                exclude_val = prev_row[w]
                curr_row[w] = include_val if include_val > exclude_val else exclude_val
            else:
                curr_row[w] = prev_row[w]

    # Backtrack from dp[n][capacity] to reconstruct the optimal parcel subset.
    selected_flags = [False] * n
    w_rem = capacity
    for i in range(n, 0, -1):
        if dp[i][w_rem] != dp[i - 1][w_rem]:
            selected_flags[i - 1] = True
            w_rem -= sorted_parcels[i - 1].weight

    selected_parcels: List[Parcel] = []
    rejected_parcels: List[Parcel] = []
    seen_stops = set()
    required_stops: List[str] = []

    for idx, parcel in enumerate(sorted_parcels):
        if selected_flags[idx]:
            selected_parcels.append(parcel)
            if parcel.destination_id not in seen_stops:
                seen_stops.add(parcel.destination_id)
                required_stops.append(parcel.destination_id)
        else:
            rejected_parcels.append(parcel)

    total_weight = sum(p.weight for p in selected_parcels)
    total_value = dp[n][capacity]

    return PackingPlan(
        sorted_parcels=list(sorted_parcels),
        selected_parcels=selected_parcels,
        rejected_parcels=rejected_parcels,
        capacity=capacity,
        total_weight=total_weight,
        total_value=total_value,
        dp_table=dp if retain_dp_table else None,
        required_stops=required_stops,
    )


def format_dp_table(
    dp_table: List[List[int]],
    sorted_parcels: List[Parcel],
    max_rows: int = 15,
    max_cols: int = 20,
) -> str:
    """Format the 2D Knapsack DP table cleanly for report/console evidence."""
    if not dp_table:
        return "(DP table not retained)"

    num_rows = len(dp_table)
    num_cols = len(dp_table[0])

    if num_rows > max_rows or num_cols > max_cols:
        return (
            f"(DP table dimensions: {num_rows} rows x {num_cols} cols; "
            f"too wide for inline display — optimal value dp[{num_rows - 1}][{num_cols - 1}] = "
            f"{dp_table[-1][-1]})"
        )

    header = f"{'Item \\ Cap':<12} | " + " ".join(f"{w:>3}" for w in range(num_cols))
    sep = "-" * len(header)
    lines = [header, sep]

    for i in range(num_rows):
        if i == 0:
            label = "0 (empty)"
        else:
            p = sorted_parcels[i - 1]
            label = f"{p.parcel_id}({p.weight}k)"
        row_str = " ".join(f"{val:>3}" for val in dp_table[i])
        lines.append(f"{label:<12} | {row_str}")

    return "\n".join(lines)
