"""Face budgets for topology-preserving collapses on a closed triangular bone."""

from math import ceil, isfinite

DEFAULT_PERCENT = 15.0
MIN_VERTICES = 300


def face_target(vertices: int, faces: int, percent: float = DEFAULT_PERCENT) -> int:
    """Each collapse removes one vertex and two faces, including on higher-genus bones."""
    if not isfinite(percent) or not 0 < percent < 100:
        raise ValueError("Bone retention must be above 0 and below 100 percent.")
    collapses = min(
        max(0, vertices - MIN_VERTICES), max(1, (faces - ceil(faces * percent / 100)) // 2)
    )
    return faces - 2 * collapses
