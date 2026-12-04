"""Select the fixed contributor rows when a layer-zero guide is captured."""

from typing import Any

import numpy as np

from anthroforge.native import segment_queries

from .guide_attachment_weights import anchors, world_vertices


def attachment_points(rows: Any, targets: Any, bindings: Any) -> Any:
    points = np.empty((len(bindings), 3))
    for target, source in enumerate(rows):
        selected = targets == target
        if selected.any():
            points[selected] = anchors(world_vertices(source), bindings[selected])
    return points


def source_obstructions(source: Any, starts: Any, ends: Any, cancel: int) -> Any:
    inverse = np.linalg.inv(np.asarray(source.frame).reshape(4, 4))
    local_starts = starts @ inverse[:3, :3].T + inverse[:3, 3]
    local_ends = ends @ inverse[:3, :3].T + inverse[:3, 3]
    return segment_queries.obstructed(source.mesh, local_starts, local_ends, None, cancel)


def visible(mesh: Any, sources: Any, records: Any, ends: Any, cancel: int) -> Any:
    ids, targets, starts = (records[k] for k in ("point_ids", "targets", "references"))
    # A sole candidate is also the mandatory closest fallback.
    multiple = np.bincount(ids)[ids] > 1
    keep = np.ones(len(ids), dtype=bool)
    if multiple.any():
        keep[multiple] = ~segment_queries.obstructed(
            mesh, starts[multiple], ends[multiple], ids[multiple], cancel
        )
    for target, source in enumerate(sources):
        check = multiple & keep & (targets != target)
        if check.any():
            keep[check] = ~source_obstructions(source, starts[check], ends[check], cancel)
    return keep


def select(mesh: Any, sources: Any, records: Any, cancel: int) -> dict[str, Any]:
    ids, targets = records["point_ids"], records["targets"]
    ends = attachment_points(sources, targets, records["bindings"])
    keep = visible(mesh, sources, records, ends, cancel)
    distances = np.linalg.norm(ends - records["references"], axis=1)
    ordered = np.lexsort((targets, distances, ids))
    _, first = np.unique(ids[ordered], return_index=True)
    closest = ordered[first]
    keep[closest[~np.isin(ids[closest], ids[keep])]] = True
    return {key: value[keep] for key, value in records.items()}
