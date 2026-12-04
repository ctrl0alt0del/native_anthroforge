"""Pack deterministic segmented sums of reference-relative point motion."""

from typing import Any

import numpy as np


def offsets(row: Any) -> Any:
    values = np.asarray(row.offsets)
    if values.shape != (len(row.outputs) + 1,) or not np.isfinite(values).all():
        raise ValueError("Point sum needs one segment per output.")
    if np.any(values != np.floor(values)) or values[0] != 0 or values[-1] != len(row.inputs):
        raise ValueError("Point sum segments must cover their inputs exactly.")
    if np.any(np.diff(values) <= 0):
        raise ValueError("Point sum outputs need at least one contribution.")
    return values.astype(np.int32)


def values(row: Any) -> tuple[Any, Any]:
    weights = np.asarray(row.weights, dtype=np.float64)
    references = np.asarray(row.references, dtype=np.float64)
    baseline = np.asarray(row.baseline, dtype=np.float64)
    if weights.shape != (len(row.inputs),) or references.shape != (len(row.inputs), 3):
        raise ValueError("Point sum weights and references must match its inputs.")
    if baseline.shape != (len(row.outputs), 3):
        raise ValueError("Point sum baseline must match its outputs.")
    terms = np.column_stack((weights, references))
    if not np.isfinite(terms).all() or not np.isfinite(baseline).all():
        raise ValueError("Point sum contains non-finite values.")
    return terms, baseline


def pack(row: Any, slots: Any, first: int) -> tuple[Any, ...]:
    ranges = offsets(row)
    terms, records = values(row)
    operations = [
        (slots[key], first + ranges[i], ranges[i + 1] - ranges[i])
        for i, key in enumerate(row.outputs)
    ]
    return operations, records, [slots[key] for key in row.inputs], terms


def identity(row: Any) -> Any:
    layout = (row.key, row.outputs, row.inputs)
    arrays = (row.offsets, row.weights, row.references, row.baseline)
    return layout + tuple(buffer_identity(value) for value in arrays)


def buffer_identity(value: Any) -> Any:
    array = np.asarray(value, dtype=np.float64)
    return array.shape, array.tobytes()
