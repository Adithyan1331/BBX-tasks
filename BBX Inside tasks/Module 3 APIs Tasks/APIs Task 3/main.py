from collections.abc import Callable
from statistics import median
from time import perf_counter

import numpy as np

from stats import (
    moving_average,
    normalise,
    replace_outliers,
    standardise,
    top_k_indices,
)


def square_with_loop(arr: np.ndarray) -> list[np.float64]:
    result = []
    for value in arr:
        result.append(value * value)
    return result


def square_with_comprehension(arr: np.ndarray) -> list[np.float64]:
    return [value * value for value in arr]


def measure(operation: Callable[[], object], repeats: int = 3) -> tuple[float, object]:
    samples = []
    result = None
    for _ in range(repeats):
        started = perf_counter()
        result = operation()
        samples.append(perf_counter() - started)
    return median(samples), result


def part_a() -> None:
    arr = np.linspace(0.0, 1.0, 1_000_000, dtype=np.float64)
    loop_time, loop_result = measure(lambda: square_with_loop(arr))
    comprehension_time, comprehension_result = measure(
        lambda: square_with_comprehension(arr)
    )
    vector_time, vector_result = measure(lambda: arr**2)

    np.testing.assert_allclose(loop_result, vector_result)
    np.testing.assert_allclose(comprehension_result, vector_result)

    print("Part A - median of 3 runs, one million float values")
    print(f"  Python loop:        {loop_time:.6f} s")
    print(f"  List comprehension: {comprehension_time:.6f} s")
    print(f"  NumPy vectorised:   {vector_time:.6f} s")
    print(f"  Loop speedup: {loop_time / vector_time:.2f}x")
    print(f"  Comprehension speedup: {comprehension_time / vector_time:.2f}x")
    print(
        "  Why: NumPy stores homogeneous values in contiguous buffers, improving "
        "memory locality and avoiding Python-object overhead. Its power operation "
        "runs in compiled native code, avoiding per-element Python interpreter and "
        "bytecode dispatch. Optimized low-level loops can use CPU vector instructions "
        "such as SIMD to process multiple values efficiently."
    )


def part_b() -> None:
    a = np.array([1, 2, 3, 4, 5])
    b = a[1:4]
    b[0] = 99
    print("Part B - after slice change:", a)

    c = a[[0, 2, 4]]
    c[0] = -1
    print("Part B - after advanced-index change:", a)
    print(
        "A basic slice returns a view into a's data, so changing b also changes a. "
        "Integer-array advanced indexing creates a copy, so changing c leaves a unchanged."
    )


def part_c() -> None:
    cases = [
        ((3, 4), (4,), (3, 4)),
        ((3, 4), (3,), None),
        ((3, 1), (1, 4), (3, 4)),
        ((2, 3), (3, 2), None),
        ((5,), (5, 1), (5, 5)),
    ]

    print("Part C - predictions before verification")
    for left, right, expected in cases:
        prediction = f"result shape {expected}" if expected is not None else "no broadcast"
        print(f"  {left} + {right}: {prediction}")

    print("Part C - NumPy verification")
    for left, right, expected in cases:
        try:
            actual = np.broadcast_shapes(left, right)
        except ValueError:
            actual = None
        if actual != expected:
            raise AssertionError(
                f"Broadcast result for {left} and {right} was {actual}, expected {expected}"
            )
        print(f"  {left} + {right}: {actual if actual is not None else 'no broadcast'}")


def part_d() -> None:
    values = np.array([1.0, 2.0, 3.0, 4.0, 100.0])
    print("Part D - vectorised stats examples")
    print("  normalise:", normalise(values))
    print("  standardise:", standardise(values))
    print("  replace_outliers:", replace_outliers(values, 1.5))
    print("  top_k_indices:", top_k_indices(values, 2))
    print("  moving_average:", moving_average(values, 3))


if __name__ == "__main__":
    part_a()
    part_b()
    part_c()
    part_d()