import numpy as np
from numpy.typing import ArrayLike, NDArray


def _as_vector(arr: ArrayLike) -> NDArray[np.float64]:
    values = np.asarray(arr, dtype=np.float64)
    if values.ndim != 1:
        raise ValueError("arr must be one-dimensional")
    if values.size == 0:
        raise ValueError("arr must not be empty")
    return values


def normalise(arr: ArrayLike) -> NDArray[np.float64]:
    values = _as_vector(arr)
    minimum = np.min(values)
    span = np.max(values) - minimum
    if span == 0:
        return np.zeros_like(values)
    return (values - minimum) / span


def standardise(arr: ArrayLike) -> NDArray[np.float64]:
    values = _as_vector(arr)
    deviation = np.std(values)
    if deviation == 0:
        return np.zeros_like(values)
    return (values - np.mean(values)) / deviation


def replace_outliers(arr: ArrayLike, n: float) -> NDArray[np.float64]:
    values = _as_vector(arr)
    if n < 0:
        raise ValueError("n must be non-negative")
    mean = np.mean(values)
    deviation = np.std(values)
    mask = np.abs(values - mean) > n * deviation
    return np.where(mask, mean, values)


def top_k_indices(arr: ArrayLike, k: int) -> NDArray[np.intp]:
    values = _as_vector(arr)
    if not isinstance(k, (int, np.integer)):
        raise TypeError("k must be an integer")
    if k < 0 or k > values.size:
        raise ValueError("k must be between zero and the array size")
    if k == 0:
        return np.empty(0, dtype=np.intp)
    selected = np.argpartition(values, values.size - k)[-k:]
    return selected[np.argsort(values[selected])[::-1]]


def moving_average(arr: ArrayLike, w: int) -> NDArray[np.float64]:
    values = _as_vector(arr)
    if not isinstance(w, (int, np.integer)):
        raise TypeError("w must be an integer")
    if w < 1 or w > values.size:
        raise ValueError("w must be between one and the array size")
    weights = np.full(w, 1.0 / w, dtype=np.float64)
    return np.convolve(values, weights, mode="valid")
