# ─────────────────────────────────────────────────────────────────────────────
# Standard library imports
# ─────────────────────────────────────────────────────────────────────────────
import math
import random
import threading
import time
import tkinter as tk
from dataclasses import dataclass, field
from tkinter import messagebox, ttk
from typing import Callable, Generator, Optional

# ─────────────────────────────────────────────────────────────────────────────
# Constants — visual theme and layout
# ─────────────────────────────────────────────────────────────────────────────

# Dark-theme colour palette
BG_COLOR = "#0d1117"  # Main background (GitHub dark)
PANEL_COLOR = "#161b22"  # Sidebar / panel background
ACCENT_COLOR = "#58a6ff"  # Primary accent (soft blue)
ACCENT2_COLOR = "#3fb950"  # Secondary accent (green)
TEXT_COLOR = "#e6edf3"  # Primary text
MUTED_COLOR = "#8b949e"  # Secondary / muted text
BORDER_COLOR = "#30363d"  # Subtle borders

# Bar colour states
BAR_DEFAULT = "#3d8bcd"  # Normal, unsorted bar
BAR_COMPARE = "#f0883e"  # Bars being compared (orange)
BAR_SWAP = "#ff7b72"  # Bars being swapped (red-ish)
BAR_SORTED = "#3fb950"  # Bars in final position (green)
BAR_PIVOT = "#d2a8ff"  # Pivot element (purple)
BAR_BUCKET = "#ffa657"  # Bucket boundary indicator

# Canvas layout
CANVAS_PADDING = 10  # Pixels of padding on all sides
MIN_BAR_WIDTH = 2  # Minimum rendered bar width in pixels

# Animation speed presets (sleep seconds per frame)
SPEED_MAP: dict[str, float] = {
    "Slow": 0.12,
    "Medium": 0.045,
    "Fast": 0.008,
    "Instant": 0.001,
}

# ─────────────────────────────────────────────────────────────────────────────
# Data structures
# ─────────────────────────────────────────────────────────────────────────────


@dataclass
class AlgorithmInfo:
    """Static metadata and Big-O complexity for a sorting algorithm.

    Attributes:
        name: Human-readable algorithm name.
        time_best: Best-case time complexity string.
        time_avg: Average-case time complexity string.
        time_worst: Worst-case time complexity string.
        space: Space complexity string.
        stable: Whether the algorithm is stable.
        description: One-sentence summary of the algorithm.
    """

    name: str
    time_best: str
    time_avg: str
    time_worst: str
    space: str
    stable: bool
    description: str


@dataclass
class RunMetrics:
    """Mutable metrics accumulated during a single sorting run.

    Attributes:
        comparisons: Number of element comparisons performed.
        swaps: Number of element swaps (or writes for counting-style sorts).
        elapsed_ms: Wall-clock time in milliseconds for the full sort.
        array_accesses: Total read+write operations on the array.
    """

    comparisons: int = 0
    swaps: int = 0
    elapsed_ms: float = 0.0
    array_accesses: int = 0

    def reset(self) -> None:
        """Reset all counters to zero."""
        self.comparisons = 0
        self.swaps = 0
        self.elapsed_ms = 0.0
        self.array_accesses = 0


# ─────────────────────────────────────────────────────────────────────────────
# Algorithm metadata registry
# ─────────────────────────────────────────────────────────────────────────────

ALGORITHM_INFO: dict[str, AlgorithmInfo] = {
    "Bubble Sort": AlgorithmInfo(
        name="Bubble Sort",
        time_best="O(n)",
        time_avg="O(n²)",
        time_worst="O(n²)",
        space="O(1)",
        stable=True,
        description="Repeatedly swap adjacent elements that are out of order.",
    ),
    "Selection Sort": AlgorithmInfo(
        name="Selection Sort",
        time_best="O(n²)",
        time_avg="O(n²)",
        time_worst="O(n²)",
        space="O(1)",
        stable=False,
        description="Find the minimum element and place it at the front, repeatedly.",
    ),
    "Insertion Sort": AlgorithmInfo(
        name="Insertion Sort",
        time_best="O(n)",
        time_avg="O(n²)",
        time_worst="O(n²)",
        space="O(1)",
        stable=True,
        description="Build the sorted array one element at a time by inserting into position.",
    ),
    "Shell Sort": AlgorithmInfo(
        name="Shell Sort",
        time_best="O(n log n)",
        time_avg="O(n log² n)",
        time_worst="O(n²)",
        space="O(1)",
        stable=False,
        description="Generalized insertion sort using diminishing gap sequences.",
    ),
    "Merge Sort": AlgorithmInfo(
        name="Merge Sort",
        time_best="O(n log n)",
        time_avg="O(n log n)",
        time_worst="O(n log n)",
        space="O(n)",
        stable=True,
        description="Divide-and-conquer: split, recursively sort, then merge halves.",
    ),
    "Quick Sort": AlgorithmInfo(
        name="Quick Sort",
        time_best="O(n log n)",
        time_avg="O(n log n)",
        time_worst="O(n²)",
        space="O(log n)",
        stable=False,
        description="Partition around a pivot and recursively sort sub-arrays.",
    ),
    "Heap Sort": AlgorithmInfo(
        name="Heap Sort",
        time_best="O(n log n)",
        time_avg="O(n log n)",
        time_worst="O(n log n)",
        space="O(1)",
        stable=False,
        description="Build a max-heap, then repeatedly extract the maximum element.",
    ),
    "Introsort": AlgorithmInfo(
        name="Introsort",
        time_best="O(n log n)",
        time_avg="O(n log n)",
        time_worst="O(n log n)",
        space="O(log n)",
        stable=False,
        description="Hybrid of Quicksort, Heapsort, and Insertionsort for worst-case guarantees.",
    ),
    "Comb Sort": AlgorithmInfo(
        name="Comb Sort",
        time_best="O(n log n)",
        time_avg="O(n²/2^p)",
        time_worst="O(n²)",
        space="O(1)",
        stable=False,
        description="Improves Bubble Sort by using gaps larger than 1 to eliminate turtles.",
    ),
    "Shaker Sort": AlgorithmInfo(
        name="Shaker Sort",
        time_best="O(n)",
        time_avg="O(n²)",
        time_worst="O(n²)",
        space="O(1)",
        stable=True,
        description="Bidirectional Bubble Sort that sweeps left-to-right then right-to-left.",
    ),
    "Odd-Even Sort": AlgorithmInfo(
        name="Odd-Even Sort",
        time_best="O(n)",
        time_avg="O(n²)",
        time_worst="O(n²)",
        space="O(1)",
        stable=True,
        description="Alternates between odd- and even-indexed adjacent pair comparisons.",
    ),
    "Counting Sort": AlgorithmInfo(
        name="Counting Sort",
        time_best="O(n+k)",
        time_avg="O(n+k)",
        time_worst="O(n+k)",
        space="O(k)",
        stable=True,
        description="Count occurrences, compute prefix sums, reconstruct — for integer keys.",
    ),
    "Radix Sort": AlgorithmInfo(
        name="Radix Sort",
        time_best="O(nk)",
        time_avg="O(nk)",
        time_worst="O(nk)",
        space="O(n+k)",
        stable=True,
        description="Sort digit-by-digit from least significant to most significant.",
    ),
    "Bucket Sort": AlgorithmInfo(
        name="Bucket Sort",
        time_best="O(n+k)",
        time_avg="O(n+k)",
        time_worst="O(n²)",
        space="O(n+k)",
        stable=True,
        description="Distribute elements into buckets, sort each bucket, then concatenate.",
    ),
}

ALGORITHM_NAMES: list[str] = list(ALGORITHM_INFO.keys())


# ─────────────────────────────────────────────────────────────────────────────
# Input validation helpers
# ─────────────────────────────────────────────────────────────────────────────


def validate_array_size(value: str) -> int:
    """Validate and parse an array-size string entered by the user.

    Args:
        value: Raw string from the UI input field.

    Returns:
        Integer array size clamped to [5, 300].

    Raises:
        ValueError: If the string cannot be converted to an integer.
    """
    size = int(value)  # Raises ValueError for non-numeric strings
    return max(5, min(300, size))  # Clamp to a sensible display range


def validate_speed(value: str) -> str:
    """Validate a speed preset name against the known SPEED_MAP.

    Args:
        value: Speed label string from the UI dropdown.

    Returns:
        The validated speed label.

    Raises:
        KeyError: If the label is not found in SPEED_MAP.
    """
    if value not in SPEED_MAP:
        raise KeyError(f"Unknown speed preset: {value!r}")
    return value


# ─────────────────────────────────────────────────────────────────────────────
# Sorting algorithm generators
#
# Each generator yields a FrameState tuple:
#   (array_copy, highlight_indices, bar_colors_override)
#
# FrameState type alias — not a NamedTuple so we keep it light:
#   list[int]            – current array snapshot
#   list[int]            – indices to highlight specially
#   dict[int, str]       – {index: colour} overrides beyond the default
#
# Generators receive a RunMetrics object they mutate for counters.
# ─────────────────────────────────────────────────────────────────────────────

FrameState = tuple[list[int], list[int], dict[int, str]]


def bubble_sort(
    arr: list[int],
    metrics: RunMetrics,
) -> Generator[FrameState, None, None]:
    """Bubble Sort generator that yields a frame after every comparison.

    Args:
        arr: Mutable list of integers to sort in-place.
        metrics: RunMetrics instance to accumulate statistics.

    Yields:
        FrameState tuples for the visualiser to render.
    """
    n = len(arr)
    for i in range(n):
        swapped = False
        for j in range(0, n - i - 1):
            metrics.comparisons += 1
            metrics.array_accesses += 2

            # Yield frame showing the two bars being compared
            yield arr[:], [j, j + 1], {j: BAR_COMPARE, j + 1: BAR_COMPARE}

            if arr[j] > arr[j + 1]:
                arr[j], arr[j + 1] = arr[j + 1], arr[j]
                metrics.swaps += 1
                metrics.array_accesses += 4
                swapped = True
                yield arr[:], [j, j + 1], {j: BAR_SWAP, j + 1: BAR_SWAP}

        # Mark the last i+1 elements as sorted (they are in final position)
        sorted_overrides = {n - k - 1: BAR_SORTED for k in range(i + 1)}
        yield arr[:], [], sorted_overrides

        if not swapped:
            # Array already sorted — mark all remaining as sorted
            break

    yield arr[:], [], {i: BAR_SORTED for i in range(n)}


def selection_sort(
    arr: list[int],
    metrics: RunMetrics,
) -> Generator[FrameState, None, None]:
    """Selection Sort generator — finds minimum and swaps to front each pass.

    Args:
        arr: Mutable list of integers to sort in-place.
        metrics: RunMetrics instance to accumulate statistics.

    Yields:
        FrameState tuples for the visualiser.
    """
    n = len(arr)
    for i in range(n):
        min_idx = i
        for j in range(i + 1, n):
            metrics.comparisons += 1
            metrics.array_accesses += 2

            # Highlight current minimum candidate and scanning bar
            overrides = {min_idx: BAR_PIVOT, j: BAR_COMPARE}
            # Mark already-sorted prefix in green
            for k in range(i):
                overrides[k] = BAR_SORTED
            yield arr[:], [min_idx, j], overrides

            if arr[j] < arr[min_idx]:
                min_idx = j

        if min_idx != i:
            arr[i], arr[min_idx] = arr[min_idx], arr[i]
            metrics.swaps += 1
            metrics.array_accesses += 4
            yield arr[:], [i, min_idx], {i: BAR_SWAP, min_idx: BAR_SWAP}

        # Mark position i as permanently sorted
        sorted_overrides = {k: BAR_SORTED for k in range(i + 1)}
        yield arr[:], [], sorted_overrides

    yield arr[:], [], {i: BAR_SORTED for i in range(n)}


def insertion_sort(
    arr: list[int],
    metrics: RunMetrics,
) -> Generator[FrameState, None, None]:
    """Insertion Sort generator — inserts each element into the sorted prefix.

    Args:
        arr: Mutable list of integers to sort in-place.
        metrics: RunMetrics instance to accumulate statistics.

    Yields:
        FrameState tuples for the visualiser.
    """
    n = len(arr)
    for i in range(1, n):
        key = arr[i]
        j = i - 1
        # Highlight the element being inserted
        yield arr[:], [i], {i: BAR_PIVOT}

        while j >= 0 and arr[j] > key:
            metrics.comparisons += 1
            metrics.array_accesses += 3
            arr[j + 1] = arr[j]
            metrics.swaps += 1
            yield arr[:], [j, j + 1], {j: BAR_COMPARE, j + 1: BAR_SWAP}
            j -= 1

        metrics.comparisons += 1  # Count the failing comparison that exits the loop
        arr[j + 1] = key
        metrics.array_accesses += 1
        yield arr[:], [j + 1], {j + 1: BAR_SORTED}

    yield arr[:], [], {i: BAR_SORTED for i in range(n)}


def shell_sort(
    arr: list[int],
    metrics: RunMetrics,
) -> Generator[FrameState, None, None]:
    """Shell Sort generator using Ciura's gap sequence for efficiency.

    Args:
        arr: Mutable list of integers to sort in-place.
        metrics: RunMetrics instance to accumulate statistics.

    Yields:
        FrameState tuples for the visualiser.
    """
    n = len(arr)
    # Ciura gap sequence (empirically optimal for most sizes)
    ciura_gaps = [701, 301, 132, 57, 23, 10, 4, 1]
    gaps = [g for g in ciura_gaps if g < n]

    for gap in gaps:
        for i in range(gap, n):
            temp = arr[i]
            j = i
            yield arr[:], [i], {i: BAR_PIVOT}  # Show element being placed

            while j >= gap and arr[j - gap] > temp:
                metrics.comparisons += 1
                metrics.array_accesses += 3
                arr[j] = arr[j - gap]
                metrics.swaps += 1
                yield arr[:], [j, j - gap], {j: BAR_SWAP, j - gap: BAR_COMPARE}
                j -= gap

            metrics.comparisons += 1
            arr[j] = temp
            metrics.array_accesses += 1
            yield arr[:], [j], {j: BAR_SORTED}

    yield arr[:], [], {i: BAR_SORTED for i in range(n)}


def merge_sort(
    arr: list[int],
    metrics: RunMetrics,
) -> Generator[FrameState, None, None]:
    """Merge Sort generator with iterative bottom-up merging for easy framing.

    Uses bottom-up merging so every merge step can be yielded without
    deep recursion complexity in the generator protocol.

    Args:
        arr: Mutable list of integers to sort in-place.
        metrics: RunMetrics instance to accumulate statistics.

    Yields:
        FrameState tuples for the visualiser.
    """
    n = len(arr)
    width = 1  # Current sub-array size being merged

    while width < n:
        for left in range(0, n, 2 * width):
            mid = min(left + width, n)
            right = min(left + 2 * width, n)

            # Merge arr[left:mid] and arr[mid:right]
            left_part = arr[left:mid]
            right_part = arr[mid:right]

            i = j = 0
            k = left
            while i < len(left_part) and j < len(right_part):
                metrics.comparisons += 1
                metrics.array_accesses += 2

                if left_part[i] <= right_part[j]:
                    arr[k] = left_part[i]
                    i += 1
                else:
                    arr[k] = right_part[j]
                    j += 1
                metrics.swaps += 1
                metrics.array_accesses += 1
                yield (
                    arr[:],
                    [k],
                    {k: BAR_SWAP, **{x: BAR_COMPARE for x in range(left, right)}},
                )
                k += 1

            # Copy remaining elements from either half
            while i < len(left_part):
                arr[k] = left_part[i]
                i += 1
                metrics.array_accesses += 1
                yield arr[:], [k], {k: BAR_SORTED}
                k += 1
            while j < len(right_part):
                arr[k] = right_part[j]
                j += 1
                metrics.array_accesses += 1
                yield arr[:], [k], {k: BAR_SORTED}
                k += 1

        width *= 2  # Double the merge width each pass

    yield arr[:], [], {i: BAR_SORTED for i in range(n)}


def quick_sort(
    arr: list[int],
    metrics: RunMetrics,
) -> Generator[FrameState, None, None]:
    """Quick Sort generator using an iterative approach (stack-simulated recursion).

    Uses median-of-three pivot selection to avoid worst-case on sorted input.

    Args:
        arr: Mutable list of integers to sort in-place.
        metrics: RunMetrics instance to accumulate statistics.

    Yields:
        FrameState tuples for the visualiser.
    """

    def _median_of_three(lo: int, hi: int) -> int:
        """Return the index of the median value among arr[lo], arr[mid], arr[hi]."""
        mid = (lo + hi) // 2
        # Sort the three candidates in-place and use arr[mid] as pivot
        if arr[lo] > arr[mid]:
            arr[lo], arr[mid] = arr[mid], arr[lo]
        if arr[lo] > arr[hi]:
            arr[lo], arr[hi] = arr[hi], arr[lo]
        if arr[mid] > arr[hi]:
            arr[mid], arr[hi] = arr[hi], arr[mid]
        return mid

    def _partition(lo: int, hi: int) -> Generator[FrameState, None, int]:
        """Lomuto-style partition; yields frames and returns pivot final index."""
        pivot_idx = _median_of_three(lo, hi)
        pivot_val = arr[pivot_idx]
        # Move pivot to the end
        arr[pivot_idx], arr[hi] = arr[hi], arr[pivot_idx]
        metrics.swaps += 1

        store = lo
        for idx in range(lo, hi):
            metrics.comparisons += 1
            metrics.array_accesses += 2
            yield arr[:], [idx, hi], {idx: BAR_COMPARE, hi: BAR_PIVOT}

            if arr[idx] <= pivot_val:
                arr[store], arr[idx] = arr[idx], arr[store]
                metrics.swaps += 1
                metrics.array_accesses += 4
                yield arr[:], [store, idx], {store: BAR_SWAP, idx: BAR_SWAP}
                store += 1

        # Place pivot in its final sorted position
        arr[store], arr[hi] = arr[hi], arr[store]
        metrics.swaps += 1
        return store

    # Iterative quick sort using an explicit stack instead of call stack
    stack: list[tuple[int, int]] = [(0, len(arr) - 1)]
    n = len(arr)

    while stack:
        lo, hi = stack.pop()
        if lo >= hi:
            continue

        # Run partition and yield every frame it produces
        gen = _partition(lo, hi)
        pivot_final: Optional[int] = None
        try:
            while True:
                frame = next(gen)
                yield frame
        except StopIteration as e:
            pivot_final = e.value  # type: ignore[assignment]

        if pivot_final is not None:
            # Mark pivot in its final position
            yield arr[:], [pivot_final], {pivot_final: BAR_SORTED}
            stack.append((lo, pivot_final - 1))
            stack.append((pivot_final + 1, hi))

    yield arr[:], [], {i: BAR_SORTED for i in range(n)}


def heap_sort(
    arr: list[int],
    metrics: RunMetrics,
) -> Generator[FrameState, None, None]:
    """Heap Sort generator — builds max-heap then extracts elements.

    Args:
        arr: Mutable list of integers to sort in-place.
        metrics: RunMetrics instance to accumulate statistics.

    Yields:
        FrameState tuples for the visualiser.
    """
    n = len(arr)

    def _heapify(size: int, root: int) -> Generator[FrameState, None, None]:
        """Sift the element at `root` down to restore max-heap property."""
        largest = root
        left = 2 * root + 1
        right = 2 * root + 2

        if left < size:
            metrics.comparisons += 1
            metrics.array_accesses += 2
            if arr[left] > arr[largest]:
                largest = left

        if right < size:
            metrics.comparisons += 1
            metrics.array_accesses += 2
            if arr[right] > arr[largest]:
                largest = right

        if largest != root:
            arr[root], arr[largest] = arr[largest], arr[root]
            metrics.swaps += 1
            metrics.array_accesses += 4
            yield arr[:], [root, largest], {root: BAR_SWAP, largest: BAR_COMPARE}
            yield from _heapify(size, largest)
        else:
            yield arr[:], [root], {root: BAR_COMPARE}

    # Phase 1: Build the max-heap (heapify from last internal node to root)
    for i in range(n // 2 - 1, -1, -1):
        yield from _heapify(n, i)

    # Phase 2: Repeatedly extract the max and place at the end
    for i in range(n - 1, 0, -1):
        arr[0], arr[i] = arr[i], arr[0]
        metrics.swaps += 1
        metrics.array_accesses += 4
        yield arr[:], [0, i], {0: BAR_SWAP, i: BAR_SORTED}
        yield from _heapify(i, 0)

    yield arr[:], [], {i: BAR_SORTED for i in range(n)}


def introsort(
    arr: list[int],
    metrics: RunMetrics,
) -> Generator[FrameState, None, None]:
    """Introsort generator — Quick → Heap fallback → Insertion for small chunks.

    Switches to Heapsort when recursion depth exceeds 2·log₂(n) to guarantee
    O(n log n) worst-case, and to Insertion Sort for sub-arrays ≤ 16 elements.

    Args:
        arr: Mutable list of integers to sort in-place.
        metrics: RunMetrics instance to accumulate statistics.

    Yields:
        FrameState tuples for the visualiser.
    """
    n = len(arr)
    if n <= 1:
        return

    # Maximum allowed recursion depth before switching to Heapsort
    max_depth = 2 * math.floor(math.log2(n)) if n > 1 else 1
    INSERTION_THRESHOLD = 16  # Sub-arrays smaller than this use Insertion Sort

    def _partial_heapify(
        arr_: list[int], size: int, root: int
    ) -> Generator[FrameState, None, None]:
        """Max-heap sift-down for Introsort's fallback phase."""
        largest = root
        left, right = 2 * root + 1, 2 * root + 2
        if left < size:
            metrics.comparisons += 1
            if arr_[left] > arr_[largest]:
                largest = left
        if right < size:
            metrics.comparisons += 1
            if arr_[right] > arr_[largest]:
                largest = right
        if largest != root:
            arr_[root], arr_[largest] = arr_[largest], arr_[root]
            metrics.swaps += 1
            yield arr[:], [root, largest], {root: BAR_SWAP, largest: BAR_COMPARE}
            yield from _partial_heapify(arr_, size, largest)

    def _heapsort_range(lo: int, hi: int) -> Generator[FrameState, None, None]:
        """Heapsort the sub-array arr[lo:hi+1]."""
        sub = arr[lo : hi + 1]
        size = len(sub)
        # Build max-heap
        for i in range(size // 2 - 1, -1, -1):
            yield from _partial_heapify(sub, size, i)
            arr[lo : hi + 1] = sub
            yield arr[:], [], {}
        # Extract elements
        for i in range(size - 1, 0, -1):
            sub[0], sub[i] = sub[i], sub[0]
            metrics.swaps += 1
            arr[lo : hi + 1] = sub
            yield arr[:], [lo, lo + i], {lo: BAR_SWAP, lo + i: BAR_SORTED}
            yield from _partial_heapify(sub, i, 0)
            arr[lo : hi + 1] = sub

    def _insertion_range(lo: int, hi: int) -> Generator[FrameState, None, None]:
        """Insertion sort the sub-array arr[lo:hi+1]."""
        for i in range(lo + 1, hi + 1):
            key = arr[i]
            j = i - 1
            while j >= lo and arr[j] > key:
                metrics.comparisons += 1
                arr[j + 1] = arr[j]
                metrics.swaps += 1
                yield arr[:], [j, j + 1], {j: BAR_COMPARE, j + 1: BAR_SWAP}
                j -= 1
            metrics.comparisons += 1
            arr[j + 1] = key
            yield arr[:], [j + 1], {j + 1: BAR_SORTED}

    def _quicksort(lo: int, hi: int, depth: int) -> Generator[FrameState, None, None]:
        """Recursive Introsort dispatcher."""
        if hi - lo < 1:
            return

        if hi - lo < INSERTION_THRESHOLD:
            # Small sub-array — Insertion Sort is fastest in practice
            yield from _insertion_range(lo, hi)
            return

        if depth == 0:
            # Depth budget exhausted — fall back to guaranteed O(n log n) Heapsort
            yield from _heapsort_range(lo, hi)
            return

        # Standard Lomuto partition with median-of-three pivot
        mid = (lo + hi) // 2
        if arr[lo] > arr[mid]:
            arr[lo], arr[mid] = arr[mid], arr[lo]
        if arr[lo] > arr[hi]:
            arr[lo], arr[hi] = arr[hi], arr[lo]
        if arr[mid] > arr[hi]:
            arr[mid], arr[hi] = arr[hi], arr[mid]

        pivot = arr[mid]
        arr[mid], arr[hi] = arr[hi], arr[mid]
        store = lo

        for idx in range(lo, hi):
            metrics.comparisons += 1
            metrics.array_accesses += 2
            yield arr[:], [idx, hi], {idx: BAR_COMPARE, hi: BAR_PIVOT}
            if arr[idx] <= pivot:
                arr[store], arr[idx] = arr[idx], arr[store]
                metrics.swaps += 1
                yield arr[:], [store, idx], {store: BAR_SWAP, idx: BAR_SWAP}
                store += 1

        arr[store], arr[hi] = arr[hi], arr[store]
        metrics.swaps += 1
        yield arr[:], [store], {store: BAR_SORTED}

        yield from _quicksort(lo, store - 1, depth - 1)
        yield from _quicksort(store + 1, hi, depth - 1)

    yield from _quicksort(0, n - 1, max_depth)
    yield arr[:], [], {i: BAR_SORTED for i in range(n)}


def comb_sort(
    arr: list[int],
    metrics: RunMetrics,
) -> Generator[FrameState, None, None]:
    """Comb Sort generator — Bubble Sort with shrinking gap sizes.

    Uses the shrink factor 1.3, which is empirically optimal.

    Args:
        arr: Mutable list of integers to sort in-place.
        metrics: RunMetrics instance to accumulate statistics.

    Yields:
        FrameState tuples for the visualiser.
    """
    n = len(arr)
    gap = n
    shrink = 1.3  # Optimal shrink factor
    sorted_flag = False

    while not sorted_flag:
        # Reduce gap; ensure it reaches 1 to finish like Bubble Sort
        gap = max(1, int(gap / shrink))
        sorted_flag = gap == 1  # Assume sorted on final pass unless a swap occurs

        for i in range(n - gap):
            metrics.comparisons += 1
            metrics.array_accesses += 2
            yield arr[:], [i, i + gap], {i: BAR_COMPARE, i + gap: BAR_COMPARE}

            if arr[i] > arr[i + gap]:
                arr[i], arr[i + gap] = arr[i + gap], arr[i]
                metrics.swaps += 1
                metrics.array_accesses += 4
                sorted_flag = False  # A swap means we need at least one more pass
                yield arr[:], [i, i + gap], {i: BAR_SWAP, i + gap: BAR_SWAP}

    yield arr[:], [], {i: BAR_SORTED for i in range(n)}


def shaker_sort(
    arr: list[int],
    metrics: RunMetrics,
) -> Generator[FrameState, None, None]:
    """Shaker Sort (Cocktail Sort) generator — bidirectional Bubble Sort.

    Args:
        arr: Mutable list of integers to sort in-place.
        metrics: RunMetrics instance to accumulate statistics.

    Yields:
        FrameState tuples for the visualiser.
    """
    n = len(arr)
    lo, hi = 0, n - 1
    sorted_overrides: dict[int, str] = {}

    while lo < hi:
        # Forward sweep: bubble the maximum to the right
        swapped = False
        for i in range(lo, hi):
            metrics.comparisons += 1
            metrics.array_accesses += 2
            yield (
                arr[:],
                [i, i + 1],
                {i: BAR_COMPARE, i + 1: BAR_COMPARE, **sorted_overrides},
            )
            if arr[i] > arr[i + 1]:
                arr[i], arr[i + 1] = arr[i + 1], arr[i]
                metrics.swaps += 1
                swapped = True
                yield (
                    arr[:],
                    [i, i + 1],
                    {i: BAR_SWAP, i + 1: BAR_SWAP, **sorted_overrides},
                )
        sorted_overrides[hi] = BAR_SORTED
        hi -= 1

        if not swapped:
            break

        # Backward sweep: bubble the minimum to the left
        swapped = False
        for i in range(hi, lo, -1):
            metrics.comparisons += 1
            metrics.array_accesses += 2
            yield (
                arr[:],
                [i, i - 1],
                {i: BAR_COMPARE, i - 1: BAR_COMPARE, **sorted_overrides},
            )
            if arr[i] < arr[i - 1]:
                arr[i], arr[i - 1] = arr[i - 1], arr[i]
                metrics.swaps += 1
                swapped = True
                yield (
                    arr[:],
                    [i, i - 1],
                    {i: BAR_SWAP, i - 1: BAR_SWAP, **sorted_overrides},
                )
        sorted_overrides[lo] = BAR_SORTED
        lo += 1

        if not swapped:
            break

    yield arr[:], [], {i: BAR_SORTED for i in range(n)}


def odd_even_sort(
    arr: list[int],
    metrics: RunMetrics,
) -> Generator[FrameState, None, None]:
    """Odd-Even (Brick) Sort generator — parallel-friendly adjacent comparisons.

    Args:
        arr: Mutable list of integers to sort in-place.
        metrics: RunMetrics instance to accumulate statistics.

    Yields:
        FrameState tuples for the visualiser.
    """
    n = len(arr)
    is_sorted = False

    while not is_sorted:
        is_sorted = True

        # Odd-indexed pass: compare (1,2), (3,4), (5,6), …
        for i in range(1, n - 1, 2):
            metrics.comparisons += 1
            metrics.array_accesses += 2
            yield arr[:], [i, i + 1], {i: BAR_COMPARE, i + 1: BAR_COMPARE}
            if arr[i] > arr[i + 1]:
                arr[i], arr[i + 1] = arr[i + 1], arr[i]
                metrics.swaps += 1
                is_sorted = False
                yield arr[:], [i, i + 1], {i: BAR_SWAP, i + 1: BAR_SWAP}

        # Even-indexed pass: compare (0,1), (2,3), (4,5), …
        for i in range(0, n - 1, 2):
            metrics.comparisons += 1
            metrics.array_accesses += 2
            yield arr[:], [i, i + 1], {i: BAR_COMPARE, i + 1: BAR_COMPARE}
            if arr[i] > arr[i + 1]:
                arr[i], arr[i + 1] = arr[i + 1], arr[i]
                metrics.swaps += 1
                is_sorted = False
                yield arr[:], [i, i + 1], {i: BAR_SWAP, i + 1: BAR_SWAP}

    yield arr[:], [], {i: BAR_SORTED for i in range(n)}


def counting_sort(
    arr: list[int],
    metrics: RunMetrics,
) -> Generator[FrameState, None, None]:
    """Counting Sort generator for non-negative integers.

    This is a non-comparison sort. Metrics track array reads/writes.
    Visualisation shows the reconstruction phase bar-by-bar.

    Args:
        arr: Mutable list of non-negative integers to sort in-place.
        metrics: RunMetrics instance to accumulate statistics.

    Yields:
        FrameState tuples for the visualiser.
    """
    n = len(arr)
    if n == 0:
        return

    max_val = max(arr)
    min_val = min(arr)
    range_val = max_val - min_val + 1

    # Count occurrences of each value
    counts: list[int] = [0] * range_val
    for val in arr:
        counts[val - min_val] += 1
        metrics.array_accesses += 1

    # Compute prefix sums (cumulative positions)
    for i in range(1, range_val):
        counts[i] += counts[i - 1]

    # Reconstruct the sorted array from the count table
    output: list[int] = [0] * n
    for val in reversed(arr):
        pos = counts[val - min_val] - 1
        output[pos] = val
        counts[val - min_val] -= 1
        metrics.swaps += 1
        metrics.array_accesses += 2

    # Write back to original array one element at a time, yielding each step
    for i in range(n):
        arr[i] = output[i]
        metrics.array_accesses += 1
        yield arr[:], [i], {i: BAR_SWAP}

    yield arr[:], [], {i: BAR_SORTED for i in range(n)}


def radix_sort(
    arr: list[int],
    metrics: RunMetrics,
) -> Generator[FrameState, None, None]:
    """Radix Sort (LSD) generator — sorts digit-by-digit using Counting Sort.

    Args:
        arr: Mutable list of non-negative integers to sort in-place.
        metrics: RunMetrics instance to accumulate statistics.

    Yields:
        FrameState tuples for the visualiser.
    """
    n = len(arr)
    if n == 0:
        return

    max_val = max(arr)
    exp = 1  # Current digit place value (1 = ones, 10 = tens, …)

    while max_val // exp > 0:
        # Stable counting sort on the current digit
        output: list[int] = [0] * n
        counts: list[int] = [0] * 10  # Digits 0–9

        for val in arr:
            digit = (val // exp) % 10
            counts[digit] += 1
            metrics.array_accesses += 1

        for i in range(1, 10):
            counts[i] += counts[i - 1]

        for val in reversed(arr):
            digit = (val // exp) % 10
            pos = counts[digit] - 1
            output[pos] = val
            counts[digit] -= 1
            metrics.swaps += 1

        # Animate the write-back for this digit pass
        for i in range(n):
            arr[i] = output[i]
            metrics.array_accesses += 1
            yield arr[:], [i], {i: BAR_SWAP}

        # Yield a full-array frame between digit passes
        yield arr[:], [], {i: BAR_COMPARE for i in range(n)}
        exp *= 10

    yield arr[:], [], {i: BAR_SORTED for i in range(n)}


def bucket_sort(
    arr: list[int],
    metrics: RunMetrics,
) -> Generator[FrameState, None, None]:
    """Bucket Sort generator — distributes into buckets, sorts, concatenates.

    Uses n equally-sized buckets spanning [min, max]. Each bucket is sorted
    with Python's built-in sort (Timsort), then values are written back.

    Args:
        arr: Mutable list of integers to sort in-place.
        metrics: RunMetrics instance to accumulate statistics.

    Yields:
        FrameState tuples for the visualiser.
    """
    n = len(arr)
    if n == 0:
        return

    min_val = min(arr)
    max_val = max(arr)
    bucket_count = max(1, n // 2)  # Heuristic: n/2 buckets

    value_range = max_val - min_val + 1
    # Avoid division by zero for uniform arrays
    bucket_size = max(1, math.ceil(value_range / bucket_count))

    # Distribute each element into its bucket
    buckets: list[list[int]] = [[] for _ in range(bucket_count)]
    for val in arr:
        idx = min((val - min_val) // bucket_size, bucket_count - 1)
        buckets[idx].append(val)
        metrics.array_accesses += 1
        metrics.comparisons += 1

    # Show elements being distributed (highlight boundary bars)
    yield arr[:], [], {i: BAR_BUCKET for i in range(0, n, max(1, n // bucket_count))}

    # Sort each bucket (using Timsort) and write back
    write_pos = 0
    for bucket in buckets:
        bucket.sort()  # In-place sort of the bucket
        metrics.comparisons += len(bucket)  # Approximate count

        for val in bucket:
            arr[write_pos] = val
            metrics.swaps += 1
            metrics.array_accesses += 1
            yield arr[:], [write_pos], {write_pos: BAR_SWAP}
            write_pos += 1

    yield arr[:], [], {i: BAR_SORTED for i in range(n)}


# ─────────────────────────────────────────────────────────────────────────────
# Algorithm dispatcher — maps name → generator factory function
# ─────────────────────────────────────────────────────────────────────────────

SORT_FUNCTIONS: dict[
    str, Callable[[list[int], RunMetrics], Generator[FrameState, None, None]]
] = {
    "Bubble Sort": bubble_sort,
    "Selection Sort": selection_sort,
    "Insertion Sort": insertion_sort,
    "Shell Sort": shell_sort,
    "Merge Sort": merge_sort,
    "Quick Sort": quick_sort,
    "Heap Sort": heap_sort,
    "Introsort": introsort,
    "Comb Sort": comb_sort,
    "Shaker Sort": shaker_sort,
    "Odd-Even Sort": odd_even_sort,
    "Counting Sort": counting_sort,
    "Radix Sort": radix_sort,
    "Bucket Sort": bucket_sort,
}


# ─────────────────────────────────────────────────────────────────────────────
# Tkinter Application
# ─────────────────────────────────────────────────────────────────────────────


def build_app() -> tk.Tk:
    """Build and return the fully configured Tkinter root window.

    All widget creation, layout, event bindings, and state variables
    are defined inside this factory function, keeping global scope clean.

    Returns:
        Configured tk.Tk root window ready to call mainloop() on.
    """

    # ── Root window setup ────────────────────────────────────────────────────
    root = tk.Tk()
    root.title("Sorting Algorithm Visualizer")
    root.configure(bg=BG_COLOR)
    root.resizable(True, True)
    root.minsize(900, 620)

    # ── Shared state variables ────────────────────────────────────────────────
    arr_state: list[int] = []  # Current array being displayed
    metrics: RunMetrics = RunMetrics()
    is_running: bool = False  # Animation in progress
    stop_requested: bool = False  # User pressed Stop

    # Tkinter variables for widget binding
    var_algo: tk.StringVar = tk.StringVar(value=ALGORITHM_NAMES[0])
    var_size: tk.StringVar = tk.StringVar(value="60")
    var_speed: tk.StringVar = tk.StringVar(value="Medium")
    var_input: tk.StringVar = tk.StringVar(value="Random")

    # ── Helper: apply ttk dark theme styles ──────────────────────────────────
    style = ttk.Style(root)
    style.theme_use("clam")

    style.configure("TFrame", background=BG_COLOR)
    style.configure("Panel.TFrame", background=PANEL_COLOR)
    style.configure(
        "TLabel", background=BG_COLOR, foreground=TEXT_COLOR, font=("Consolas", 10)
    )
    style.configure(
        "Panel.TLabel",
        background=PANEL_COLOR,
        foreground=TEXT_COLOR,
        font=("Consolas", 10),
    )
    style.configure(
        "Header.TLabel",
        background=PANEL_COLOR,
        foreground=ACCENT_COLOR,
        font=("Consolas", 12, "bold"),
    )
    style.configure(
        "Metric.TLabel",
        background=PANEL_COLOR,
        foreground=ACCENT2_COLOR,
        font=("Consolas", 11, "bold"),
    )
    style.configure(
        "Muted.TLabel",
        background=PANEL_COLOR,
        foreground=MUTED_COLOR,
        font=("Consolas", 9),
    )
    style.configure(
        "Title.TLabel",
        background=BG_COLOR,
        foreground=ACCENT_COLOR,
        font=("Consolas", 14, "bold"),
    )

    style.configure(
        "TCombobox",
        fieldbackground=PANEL_COLOR,
        background=PANEL_COLOR,
        foreground=TEXT_COLOR,
        selectbackground=ACCENT_COLOR,
        selectforeground=BG_COLOR,
        arrowcolor=ACCENT_COLOR,
        font=("Consolas", 10),
    )
    style.map("TCombobox", fieldbackground=[("readonly", PANEL_COLOR)])

    style.configure(
        "TButton",
        background=ACCENT_COLOR,
        foreground=BG_COLOR,
        font=("Consolas", 10, "bold"),
        borderwidth=0,
        relief="flat",
        padding=(8, 5),
    )
    style.map(
        "TButton",
        background=[("active", "#79bbff"), ("disabled", BORDER_COLOR)],
        foreground=[("disabled", MUTED_COLOR)],
    )

    style.configure(
        "Stop.TButton",
        background="#ff7b72",
        foreground=BG_COLOR,
        font=("Consolas", 10, "bold"),
        borderwidth=0,
    )
    style.map(
        "Stop.TButton", background=[("active", "#ffa19a"), ("disabled", BORDER_COLOR)]
    )

    style.configure(
        "TEntry",
        fieldbackground=PANEL_COLOR,
        foreground=TEXT_COLOR,
        insertcolor=TEXT_COLOR,
        font=("Consolas", 10),
    )

    style.configure(
        "Horizontal.TScale",
        background=PANEL_COLOR,
        troughcolor=BORDER_COLOR,
        slidercolor=ACCENT_COLOR,
    )

    # ── Root grid layout: title | canvas | sidebar ───────────────────────────
    root.columnconfigure(0, weight=1)
    root.columnconfigure(1, weight=0, minsize=240)
    root.rowconfigure(1, weight=1)

    # Title bar
    title_frame = ttk.Frame(root, style="TFrame", padding=(12, 8))
    title_frame.grid(row=0, column=0, columnspan=2, sticky="ew")

    ttk.Label(
        title_frame, text="⬛ SORTING ALGORITHM VISUALIZER", style="Title.TLabel"
    ).pack(side="left")

    lbl_status = ttk.Label(
        title_frame, text="● IDLE", style="Title.TLabel", foreground=MUTED_COLOR
    )
    lbl_status.pack(side="right", padx=8)

    # ── Canvas (visualisation area) ───────────────────────────────────────────
    canvas_frame = ttk.Frame(root, style="TFrame")
    canvas_frame.grid(row=1, column=0, sticky="nsew", padx=(8, 4), pady=(0, 8))
    canvas_frame.rowconfigure(0, weight=1)
    canvas_frame.columnconfigure(0, weight=1)

    canvas = tk.Canvas(canvas_frame, bg=BG_COLOR, highlightthickness=0, bd=0)
    canvas.grid(row=0, column=0, sticky="nsew")

    # ── Sidebar panel ─────────────────────────────────────────────────────────
    sidebar = ttk.Frame(root, style="Panel.TFrame", padding=(10, 10))
    sidebar.grid(row=1, column=1, sticky="nsew", padx=(4, 8), pady=(0, 8))
    sidebar.columnconfigure(0, weight=1)

    def _sidebar_separator() -> None:
        """Draw a thin horizontal separator line in the sidebar."""
        sep = tk.Frame(sidebar, bg=BORDER_COLOR, height=1)
        sep.grid(sticky="ew", pady=(6, 6))

    # ── Sidebar: Algorithm selection ─────────────────────────────────────────
    ttk.Label(sidebar, text="ALGORITHM", style="Header.TLabel").grid(
        sticky="w", pady=(0, 4)
    )

    cb_algo = ttk.Combobox(
        sidebar,
        textvariable=var_algo,
        values=ALGORITHM_NAMES,
        state="readonly",
        width=24,
    )
    cb_algo.grid(sticky="ew")

    _sidebar_separator()

    # ── Sidebar: Array configuration ─────────────────────────────────────────
    ttk.Label(sidebar, text="ARRAY", style="Header.TLabel").grid(
        sticky="w", pady=(0, 4)
    )

    # Size row
    row_size = ttk.Frame(sidebar, style="Panel.TFrame")
    row_size.grid(sticky="ew")
    row_size.columnconfigure(1, weight=1)
    ttk.Label(row_size, text="Size:", style="Panel.TLabel").grid(
        row=0, column=0, sticky="w"
    )
    ent_size = ttk.Entry(row_size, textvariable=var_size, width=6)
    ent_size.grid(row=0, column=1, sticky="w", padx=(6, 0))

    # Input type row
    row_input = ttk.Frame(sidebar, style="Panel.TFrame")
    row_input.grid(sticky="ew", pady=(4, 0))
    row_input.columnconfigure(1, weight=1)
    ttk.Label(row_input, text="Input:", style="Panel.TLabel").grid(
        row=0, column=0, sticky="w"
    )
    cb_input = ttk.Combobox(
        row_input,
        textvariable=var_input,
        values=["Random", "Nearly Sorted", "Reversed", "Few Unique"],
        state="readonly",
        width=14,
    )
    cb_input.grid(row=0, column=1, sticky="w", padx=(6, 0))

    _sidebar_separator()

    # ── Sidebar: Speed control ────────────────────────────────────────────────
    ttk.Label(sidebar, text="SPEED", style="Header.TLabel").grid(
        sticky="w", pady=(0, 4)
    )
    cb_speed = ttk.Combobox(
        sidebar,
        textvariable=var_speed,
        values=list(SPEED_MAP.keys()),
        state="readonly",
        width=14,
    )
    cb_speed.grid(sticky="w")

    _sidebar_separator()

    # ── Sidebar: Control buttons ──────────────────────────────────────────────
    ttk.Label(sidebar, text="CONTROLS", style="Header.TLabel").grid(
        sticky="w", pady=(0, 4)
    )

    btn_generate = ttk.Button(sidebar, text="⟳ Generate Array")
    btn_sort = ttk.Button(sidebar, text="▶ Start Sort")
    btn_stop = ttk.Button(sidebar, text="■ Stop", style="Stop.TButton")
    btn_step = ttk.Button(sidebar, text="▷ Step")

    for btn in (btn_generate, btn_sort, btn_stop, btn_step):
        btn.grid(sticky="ew", pady=2)

    _sidebar_separator()

    # ── Sidebar: Metrics panel ────────────────────────────────────────────────
    ttk.Label(sidebar, text="METRICS", style="Header.TLabel").grid(
        sticky="w", pady=(0, 4)
    )

    def _metric_row(label: str) -> ttk.Label:
        """Create a labelled metric row and return the value label widget."""
        f = ttk.Frame(sidebar, style="Panel.TFrame")
        f.grid(sticky="ew", pady=1)
        f.columnconfigure(1, weight=1)
        ttk.Label(f, text=label, style="Muted.TLabel").grid(row=0, column=0, sticky="w")
        val = ttk.Label(f, text="—", style="Metric.TLabel")
        val.grid(row=0, column=1, sticky="e")
        return val

    lbl_comparisons = _metric_row("Comparisons:")
    lbl_swaps = _metric_row("Swaps / Writes:")
    lbl_array_accesses = _metric_row("Array Accesses:")
    lbl_elapsed = _metric_row("Time:")

    _sidebar_separator()

    # ── Sidebar: Complexity inference panel ──────────────────────────────────
    ttk.Label(sidebar, text="COMPLEXITY INFERENCE", style="Header.TLabel").grid(
        sticky="w", pady=(0, 4)
    )

    def _complexity_row(label: str) -> ttk.Label:
        """Create a complexity row and return the value label."""
        f = ttk.Frame(sidebar, style="Panel.TFrame")
        f.grid(sticky="ew", pady=1)
        f.columnconfigure(1, weight=1)
        ttk.Label(f, text=label, style="Muted.TLabel").grid(row=0, column=0, sticky="w")
        val = ttk.Label(f, text="—", style="Panel.TLabel", foreground=ACCENT_COLOR)
        val.grid(row=0, column=1, sticky="e")
        return val

    lbl_best = _complexity_row("Best:")
    lbl_avg = _complexity_row("Average:")
    lbl_worst = _complexity_row("Worst:")
    lbl_space = _complexity_row("Space:")
    lbl_stable = _complexity_row("Stable:")

    ttk.Label(sidebar, text="", style="Muted.TLabel").grid(sticky="w")  # Small spacer
    lbl_desc = ttk.Label(
        sidebar, text="", style="Muted.TLabel", wraplength=215, justify="left"
    )
    lbl_desc.grid(sticky="ew")

    # ── Legend ────────────────────────────────────────────────────────────────
    _sidebar_separator()
    ttk.Label(sidebar, text="LEGEND", style="Header.TLabel").grid(
        sticky="w", pady=(0, 4)
    )

    legend_items = [
        (BAR_DEFAULT, "Default"),
        (BAR_COMPARE, "Comparing"),
        (BAR_SWAP, "Swapping"),
        (BAR_SORTED, "Sorted"),
        (BAR_PIVOT, "Pivot"),
    ]
    for colour, label in legend_items:
        f = ttk.Frame(sidebar, style="Panel.TFrame")
        f.grid(sticky="w", pady=1)
        swatch = tk.Frame(f, bg=colour, width=12, height=12)
        swatch.pack(side="left", padx=(0, 5))
        ttk.Label(f, text=label, style="Muted.TLabel").pack(side="left")

    # ── Internal state (closure variables) ───────────────────────────────────
    _state = {
        "arr": [],  # Current array
        "is_running": False,  # Animation thread active
        "stop_requested": False,  # User requested stop
        "step_gen": None,  # Active generator for step mode
        "frame_queue": [],  # Pre-fetched frames for smooth animation
    }

    # ── Canvas rendering function ─────────────────────────────────────────────

    def render_frame(
        data: list[int],
        color_overrides: dict[int, str],
        canvas_w: Optional[int] = None,
        canvas_h: Optional[int] = None,
    ) -> None:
        """Render one animation frame to the canvas.

        Clears the canvas and redraws every bar using the current array
        values and any per-bar colour overrides.

        Args:
            data: Array snapshot to visualise.
            color_overrides: Dict mapping bar index → hex colour string.
            canvas_w: Optional canvas width override (uses widget width if None).
            canvas_h: Optional canvas height override (uses widget height if None).
        """
        canvas.delete("all")
        if not data:
            return

        w = canvas_w or canvas.winfo_width()
        h = canvas_h or canvas.winfo_height()
        n = len(data)

        # Compute bar geometry
        bar_w = max(MIN_BAR_WIDTH, (w - 2 * CANVAS_PADDING) / n)
        max_val = max(data) if data else 1

        for i, val in enumerate(data):
            # Proportional bar height
            bar_h = max(2, (val / max_val) * (h - 2 * CANVAS_PADDING))
            x0 = CANVAS_PADDING + i * bar_w
            y0 = h - CANVAS_PADDING - bar_h
            x1 = x0 + bar_w - 1  # 1px gap between bars
            y1 = h - CANVAS_PADDING

            colour = color_overrides.get(i, BAR_DEFAULT)
            canvas.create_rectangle(x0, y0, x1, y1, fill=colour, outline="")

            # Draw value labels only when bars are wide enough to be readable
            if bar_w >= 18 and n <= 40:
                canvas.create_text(
                    (x0 + x1) / 2,
                    y0 - 3,
                    text=str(val),
                    fill=TEXT_COLOR,
                    font=("Consolas", max(7, min(10, int(bar_w * 0.55)))),
                    anchor="s",
                )

    # ── Update metric labels in the sidebar ──────────────────────────────────

    def update_metrics_labels() -> None:
        """Refresh all metric display labels from the current RunMetrics state."""
        lbl_comparisons.config(text=f"{metrics.comparisons:,}")
        lbl_swaps.config(text=f"{metrics.swaps:,}")
        lbl_array_accesses.config(text=f"{metrics.array_accesses:,}")
        lbl_elapsed.config(text=f"{metrics.elapsed_ms:.1f} ms")

    # ── Update complexity inference panel for the selected algorithm ──────────

    def update_complexity_panel(algo_name: str) -> None:
        """Populate the complexity panel with Big-O info for the chosen algorithm.

        Args:
            algo_name: Key into ALGORITHM_INFO to look up.
        """
        info = ALGORITHM_INFO.get(algo_name)
        if not info:
            return
        lbl_best.config(text=info.time_best)
        lbl_avg.config(text=info.time_avg)
        lbl_worst.config(text=info.time_worst)
        lbl_space.config(text=info.space)
        lbl_stable.config(
            text="✓ Yes" if info.stable else "✗ No",
            foreground=ACCENT2_COLOR if info.stable else "#ff7b72",
        )
        lbl_desc.config(text=info.description)

    # ── Array generation ──────────────────────────────────────────────────────

    def generate_array() -> None:
        """Generate a new array based on the current size and input-type settings.

        Validates user inputs, creates the array, stores it in shared state,
        resets metrics, and renders the initial frame.
        """
        if _state["is_running"]:
            return  # Don't regenerate while sorting

        try:
            size = validate_array_size(var_size.get())
        except ValueError:
            messagebox.showerror(
                "Invalid Input",
                f"Array size must be an integer between 5 and 300.\nGot: {var_size.get()!r}",
            )
            return

        # Update the entry to the clamped value
        var_size.set(str(size))

        input_type = var_input.get()
        values = list(range(1, size + 1))  # Base range: 1..n

        if input_type == "Random":
            random.shuffle(values)
        elif input_type == "Nearly Sorted":
            # Shuffle only ~10% of elements to create a nearly-sorted array
            swap_count = max(1, size // 10)
            for _ in range(swap_count):
                i, j = random.randint(0, size - 1), random.randint(0, size - 1)
                values[i], values[j] = values[j], values[i]
        elif input_type == "Reversed":
            values.reverse()
        elif input_type == "Few Unique":
            # Only 5 unique values, randomly assigned
            unique_vals = random.choices(range(1, 6), k=size)
            # Scale to full height range for better visual contrast
            values = [v * (size // 5) for v in unique_vals]

        _state["arr"] = values
        metrics.reset()
        _state["step_gen"] = None

        update_metrics_labels()
        update_complexity_panel(var_algo.get())
        render_frame(_state["arr"], {})
        lbl_status.config(text="● READY", foreground=ACCENT2_COLOR)

    # ── Run animation in a background thread ─────────────────────────────────

    def run_sort_thread() -> None:
        """Execute the sorting generator in a background thread.

        Drives the animation loop: pulls frames from the generator,
        schedules canvas redraws on the main thread via root.after(),
        and updates metrics in real time.

        This function must NOT touch Tkinter widgets directly
        (Tkinter is single-threaded); all widget updates go through
        root.after(0, callback).
        """
        algo_name = var_algo.get()
        sort_fn = SORT_FUNCTIONS.get(algo_name)
        if sort_fn is None:
            return

        # Work on a copy so we can regenerate after the sort without re-shuffling
        arr_copy = _state["arr"][:]
        metrics.reset()

        try:
            speed_label = validate_speed(var_speed.get())
        except KeyError:
            speed_label = "Medium"
        sleep_time = SPEED_MAP[speed_label]

        _state["is_running"] = True
        _state["stop_requested"] = False

        # Update status label on the main thread
        root.after(
            0, lambda: lbl_status.config(text="● SORTING…", foreground=BAR_COMPARE)
        )
        root.after(0, lambda: _set_buttons_running(True))

        gen = sort_fn(arr_copy, metrics)
        start_ts = time.perf_counter()

        try:
            for frame in gen:
                if _state["stop_requested"]:
                    break

                data, _highlights, overrides = frame

                # Schedule render on the main thread (thread-safe)
                snapshot = data[:]
                snap_over = dict(overrides)
                root.after(0, lambda d=snapshot, o=snap_over: render_frame(d, o))
                root.after(0, update_metrics_labels)

                time.sleep(sleep_time)

        except Exception as exc:  # Catch generator errors gracefully
            root.after(
                0,
                lambda e=exc: messagebox.showerror(
                    "Sort Error", f"An error occurred during sorting:\n{e}"
                ),
            )
        finally:
            elapsed = (time.perf_counter() - start_ts) * 1000
            metrics.elapsed_ms = elapsed

            # Write the fully sorted array back to shared state
            _state["arr"] = arr_copy

            # Final render with all bars green (if completed)
            if not _state["stop_requested"]:
                n = len(arr_copy)
                all_sorted = {i: BAR_SORTED for i in range(n)}
                root.after(0, lambda: render_frame(arr_copy, all_sorted))
                root.after(
                    0,
                    lambda: lbl_status.config(text="● DONE", foreground=ACCENT2_COLOR),
                )
            else:
                root.after(
                    0, lambda: lbl_status.config(text="● STOPPED", foreground=BAR_SWAP)
                )

            root.after(0, update_metrics_labels)
            root.after(0, lambda: _set_buttons_running(False))
            _state["is_running"] = False

    # ── Button enable / disable helper ────────────────────────────────────────

    def _set_buttons_running(running: bool) -> None:
        """Enable or disable controls based on animation state.

        Args:
            running: True while a sort is in progress; False otherwise.
        """
        state_idle = "disabled" if running else "normal"
        state_running = "normal" if running else "disabled"

        btn_generate.config(state=state_idle)
        btn_sort.config(state=state_idle)
        btn_step.config(state=state_idle)
        cb_algo.config(state="disabled" if running else "readonly")
        cb_input.config(state="disabled" if running else "readonly")
        cb_speed.config(state="disabled" if running else "readonly")
        ent_size.config(state=state_idle)
        btn_stop.config(state=state_running)

    # ── Step mode ─────────────────────────────────────────────────────────────

    def step_once() -> None:
        """Advance the sort by a single frame (step mode).

        Creates a new generator if none exists, then calls next() once,
        renders the resulting frame, and updates metrics.
        """
        if _state["is_running"]:
            return  # Full animation in progress — step not allowed

        algo_name = var_algo.get()
        sort_fn = SORT_FUNCTIONS.get(algo_name)

        if _state["step_gen"] is None:
            # Initialise generator for step mode
            metrics.reset()
            update_metrics_labels()
            _state["arr"] = _state["arr"][:]  # Ensure a fresh mutable copy
            _state["step_gen"] = sort_fn(_state["arr"], metrics)
            lbl_status.config(text="● STEPPING", foreground=ACCENT2_COLOR)

        try:
            data, _highlights, overrides = next(_state["step_gen"])
            render_frame(data, overrides)
            update_metrics_labels()
        except StopIteration:
            # Sort completed through stepping
            n = len(_state["arr"])
            render_frame(_state["arr"], {i: BAR_SORTED for i in range(n)})
            lbl_status.config(text="● DONE", foreground=ACCENT2_COLOR)
            metrics.elapsed_ms = 0.0  # Elapsed time not meaningful in step mode
            update_metrics_labels()
            _state["step_gen"] = None

    # ── Button callbacks ──────────────────────────────────────────────────────

    def on_generate() -> None:
        """Handle 'Generate Array' button click."""
        _state["step_gen"] = None  # Reset step generator when regenerating
        generate_array()

    def on_start_sort() -> None:
        """Handle 'Start Sort' button click — validates then launches thread."""
        if _state["is_running"]:
            return
        if not _state["arr"]:
            messagebox.showwarning("No Array", "Please generate an array first.")
            return
        _state["step_gen"] = None  # Clear any in-progress step session

        t = threading.Thread(target=run_sort_thread, daemon=True)
        t.start()

    def on_stop() -> None:
        """Handle 'Stop' button click — signals the animation thread to halt."""
        _state["stop_requested"] = True

    def on_algo_changed(*_: object) -> None:
        """Update the complexity panel when a new algorithm is selected."""
        update_complexity_panel(var_algo.get())
        _state["step_gen"] = None  # Reset step generator on algorithm change

    # ── Bind callbacks ────────────────────────────────────────────────────────
    btn_generate.config(command=on_generate)
    btn_sort.config(command=on_start_sort)
    btn_stop.config(command=on_stop)
    btn_step.config(command=step_once)

    var_algo.trace_add("write", on_algo_changed)

    # Disable stop button initially (nothing running)
    btn_stop.config(state="disabled")

    # ── Window resize: re-render current array ────────────────────────────────
    def on_resize(event: tk.Event) -> None:  # type: ignore[type-arg]
        """Re-render the visualisation when the canvas is resized."""
        if _state["arr"] and not _state["is_running"]:
            render_frame(_state["arr"], {})

    canvas.bind("<Configure>", on_resize)

    # ── Keyboard shortcuts ────────────────────────────────────────────────────
    root.bind("<space>", lambda _e: on_start_sort())
    root.bind("<r>", lambda _e: on_generate())
    root.bind("<s>", lambda _e: on_stop())
    root.bind("<Right>", lambda _e: step_once())

    # ── Initial state ─────────────────────────────────────────────────────────
    # Wait for the window to render once so canvas dimensions are valid
    root.after(100, generate_array)
    update_complexity_panel(var_algo.get())

    return root


# ─────────────────────────────────────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────────────────────────────────────


def main() -> None:
    """Application entry point.

    Builds the Tkinter window and enters the main event loop.
    All exceptions from the main loop are caught and reported.
    """
    try:
        root = build_app()
        root.mainloop()
    except KeyboardInterrupt:
        # Graceful exit on Ctrl-C in the terminal
        pass
    except Exception as exc:
        # Last-resort error handler for unexpected startup failures
        print(f"Fatal error: {exc}")
        raise


if __name__ == "__main__":
    main()
