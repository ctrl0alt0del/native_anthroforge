"""Area-weighted vertex normals of indexed triangles."""

from typing import Any

import numpy as np


def vertex_normals(vertices: Any, triangles: Any) -> Any:
    a, b, c = vertices[triangles].transpose(1, 0, 2)
    face = np.cross(b - a, c - a)
    result = np.zeros_like(vertices)
    for corner in triangles.T:
        np.add.at(result, corner, face)
    lengths = np.linalg.norm(result, axis=1, keepdims=True)
    return result / np.maximum(lengths, np.finfo(float).tiny)
