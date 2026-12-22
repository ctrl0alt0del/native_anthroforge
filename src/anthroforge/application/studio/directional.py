"""An explicit footprint alternative for a sheet spanning two guide regions."""
import igl
import numpy as np

from .bridges import scalar, vector
from .chart import norm, orientation, unit
from .depth import Source
from .fitting import candidate
from .transport import shifted


def areas(uv, faces):
    return orientation(*uv[faces].transpose(1, 0, 2))


def limited(uv, step, faces, floor):
    for attempt in range(40):
        bad = areas(uv+step, faces) < floor
        if not bad.any():
            return uv+step
        # Freeze constrained samples when halving has exhausted useful precision.
        step[np.unique(faces[bad])] *= .5 if attempt < 30 else 0.
    raise ValueError('Cannot smooth this projected boundary safely. Disable smoothing.')


def soften(model, faces, source):
    # Relax ray locations on the certified chart. A and its bindings stay fixed.
    chart = model.chart
    rim = igl.boundary_loop(faces)
    graph = igl.adjacency_matrix(faces).astype(float).tocsr()
    degree = np.asarray(graph.sum(1)).reshape(-1, 1)
    uv = start = chart.project(model.base)
    floor = areas(start, faces)*.16
    for _ in range(8):
        center = (graph @ uv)/degree
        center[rim] = .5*(uv[np.roll(rim, 1)]+uv[np.roll(rim, -1)])
        uv = limited(uv, .48*(center-uv), faces, floor)
    moved = shifted(chart, model.base, uv-start)
    return candidate(source, moved, faces, rim, chart)


def aligned(v, f, axis):
    return igl.per_face_normals(v, f, np.zeros(3)) @ unit(axis) > .13


def facing(guide, vertices, axis, reach):
    v, f = guide
    centers = v[f].mean(1)
    keep = (centers > vertices.min(0)-reach).all(1)
    keep &= (centers < vertices.max(0)+reach).all(1)
    return keep & aligned(v, f, axis)


def projected_faces(guide, reference, axis, reach):
    v, f = guide
    ids = np.flatnonzero(facing(guide, reference[0], axis, reach))
    centers = v[f[ids]].mean(1)
    hits = Source(*reference).hits(centers, np.tile(axis, (len(ids), 1)))
    selected = [i for i, r in zip(ids, hits, strict=True) if len(r) and abs(np.mean(r)) < reach]
    if not selected:
        raise ValueError('No guide triangles face this projection. Rotate or increase reach.')
    return np.asarray(selected)


def patch(v, faces):
    indices, local = np.unique(faces, return_inverse=True)
    return v[indices], local.reshape(-1, 3)


def selection(guide, reference, axis, reach):
    direction = vector(axis, 1.)
    if norm(direction) < 1e-6:
        raise ValueError('Choose a nonzero projection direction.')
    ids = projected_faces(guide, reference, unit(direction), scalar(reach, 1, 150))
    count, _ = igl.facet_components(guide[1][ids])
    if count != 1:
        raise ValueError(f'Projection gives {count} patches. Revise the guide or projection.')
    return ids
