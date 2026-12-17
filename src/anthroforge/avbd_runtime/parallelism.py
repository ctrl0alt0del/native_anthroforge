"""Bound child-process numerical teams before the isolated worker imports NumPy."""

import os


def capacity() -> int:
    return max(1, (os.cpu_count() or 1) - 1)


def workers(limit: int) -> int:
    return min(limit, capacity())


def configure() -> None:
    team = max(1, capacity() // workers(8))
    for variable in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ.setdefault(variable, str(team))
    os.environ.setdefault("OMP_MAX_ACTIVE_LEVELS", "1")
