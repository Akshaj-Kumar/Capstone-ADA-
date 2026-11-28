"""Phase 2A: Parcel Prioritization using Merge Sort.

Implements a bottom-up/top-down stable Merge Sort from scratch rather than
relying solely on Python's built-in sort, satisfying the algorithmic
implementation requirement while guaranteeing O(n log n) worst-case runtime.
"""

from __future__ import annotations

from typing import Callable, List, Tuple

from src.models import Parcel


def default_parcel_key(parcel: Parcel) -> Tuple[int, int, str]:
    """Primary dispatch key: earliest deadline first, then highest priority, then ID.

    Negative priority converts a 1..5 max-priority tier into ascending sort order.
    """
    return (parcel.deadline, -parcel.priority, parcel.parcel_id)


def merge_sort_parcels(
    parcels: List[Parcel],
    key_fn: Callable[[Parcel], Tuple[int, int, str]] = default_parcel_key,
) -> List[Parcel]:
    """Sort parcels stably in O(n log n) time and O(n) auxiliary space using Merge Sort.

    Why Merge Sort:
        - Worst-case time complexity is strictly O(n log n), unlike Quick Sort (O(n^2)).
        - Stability preserves input order when two parcels share deadline & priority.

    Args:
        parcels: Input list of Parcel objects (not mutated).
        key_fn: Sort key extractor returning a comparable tuple.

    Returns:
        A new list of Parcel objects ordered by key_fn ascending.
    """
    n = len(parcels)
    if n <= 1:
        return list(parcels)

    # Precompute keys once per item (decorate-sort-undecorate) to avoid repeated key calls.
    decorated = [(key_fn(p), idx, p) for idx, p in enumerate(parcels)]
    sorted_decorated = _merge_sort_recursive(decorated)
    return [item[2] for item in sorted_decorated]


def _merge_sort_recursive(
    items: List[Tuple[Tuple[int, int, str], int, Parcel]],
) -> List[Tuple[Tuple[int, int, str], int, Parcel]]:
    """Recursively split and merge decorated parcel tuples."""
    if len(items) <= 1:
        return items

    mid = len(items) // 2
    left = _merge_sort_recursive(items[:mid])
    right = _merge_sort_recursive(items[mid:])
    return _merge(left, right)


def _merge(
    left: List[Tuple[Tuple[int, int, str], int, Parcel]],
    right: List[Tuple[Tuple[int, int, str], int, Parcel]],
) -> List[Tuple[Tuple[int, int, str], int, Parcel]]:
    """Merge two sorted lists stably (`<=` on key ensures stability)."""
    merged: List[Tuple[Tuple[int, int, str], int, Parcel]] = []
    i = 0
    j = 0
    len_left = len(left)
    len_right = len(right)

    while i < len_left and j < len_right:
        # Compare only the user key (index 0); <= keeps left item first on ties (stable).
        if left[i][0] <= right[j][0]:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1

    if i < len_left:
        merged.extend(left[i:])
    if j < len_right:
        merged.extend(right[j:])
    return merged
