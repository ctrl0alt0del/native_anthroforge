"""Shape quality of an updated guide against its capture: edge stretch and turned-over faces.

The strict audit proves the guide is valid; these figures say whether it still looks like the guide
that was built, so spikes and stretched patches are reported rather than hidden.
"""

from typing import Any

import numpy as np

TURNED = 0.0  # Cosine below which a face counts as turned over (more than 90 degrees).


def measured(captured: Any, updated: Any, triangles: Any) -> dict[str, Any]:
    faces = np.asarray(triangles, np.int64).reshape(-1, 3)
    ratio = stretch(np.asarray(captured, float), np.asarray(updated, float), faces)
    return dict(
        stretch_p99=float(np.percentile(ratio, 99)),
        stretch_max=float(ratio.max()),
        turned_faces=int((turning(captured, updated, faces) < TURNED).sum()),
    )


def stretch(captured: Any, updated: Any, faces: Any) -> Any:
    edges = np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    before = np.linalg.norm(captured[edges[:, 0]] - captured[edges[:, 1]], axis=1)
    after = np.linalg.norm(updated[edges[:, 0]] - updated[edges[:, 1]], axis=1)
    return after / np.maximum(before, 1e-12)


def turning(captured: Any, updated: Any, faces: Any) -> Any:
    def normals(points: Any) -> Any:
        points = np.asarray(points, float)
        corners = points[faces]
        return np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])

    before, after = normals(captured), normals(updated)
    lengths = np.linalg.norm(before, axis=1) * np.linalg.norm(after, axis=1)
    return (before * after).sum(1) / np.maximum(lengths, 1e-24)
