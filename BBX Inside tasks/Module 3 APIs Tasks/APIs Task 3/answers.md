# Vectorise It, and Measure the Difference

Run `python -m pip install -r requirements.txt` and then `python main.py`. The script benchmarks all three methods on one million floats, reports median timings over three runs and both speedup factors, prints the view/copy and broadcasting checks, and demonstrates the functions in `stats.py`. Timing results vary by machine, so the script prints the measured values each time.

## Part A - Why vectorised NumPy is faster

One run in the current environment measured the Python loop at `0.073360 s`, the list comprehension at `0.070974 s`, and NumPy at `0.001585 s`. That is a `46.28x` speedup over the loop and a `44.77x` speedup over the comprehension; rerunning the script may yield different timings.

NumPy stores homogeneous values in contiguous buffers, improving memory locality and avoiding Python-object overhead. Its power operation runs in compiled native code, avoiding per-element Python interpreter and bytecode dispatch. Optimized low-level loops can use CPU vector instructions such as SIMD to process multiple values efficiently.

## Part B - Views and copies

After changing `b`, `a` prints as `[ 1 99  3  4  5]`; after changing `c`, `a` still prints as `[ 1 99  3  4  5]`.

A basic slice returns a view into `a`'s data, so changing `b` also changes `a`. Integer-array advanced indexing creates a copy, so changing `c` leaves `a` unchanged.

## Part C - Broadcasting predictions

| Shapes | Prediction |
| --- | --- |
| `(3, 4) + (4,)` | Broadcasts to `(3, 4)` |
| `(3, 4) + (3,)` | Does not broadcast |
| `(3, 1) + (1, 4)` | Broadcasts to `(3, 4)` |
| `(2, 3) + (3, 2)` | Does not broadcast |
| `(5,) + (5, 1)` | Broadcasts to `(5, 5)` |

`main.py` verifies each prediction with `numpy.broadcast_shapes`.

## Part D - Vectorised statistics

The functions in `stats.py` use NumPy operations rather than Python loops. Constant arrays normalise and standardise to zeros; `top_k_indices` returns indices in descending value order; `moving_average` returns the valid-window averages.
