import igl
import numpy as np

from .frames import surface_frame
from .geometry import coords
from .trace import follow, scalar


def anchors(ctx, ids, trace):
    a, _, f = ctx.parts[ctx.bone]
    _, closest, p = igl.point_mesh_squared_distance(ctx.x[ids], a, f.astype(np.int64))

    which = closest.copy()
    good = trace.status == 1
    which[good] = trace.face[good] - ctx.sk.starts[ctx.bone]
    point = np.where(good[:, None], trace.xyz, p)
    bary = coords(point, a[f[which]])
    if np.min(bary) <= -1e-3 or np.max(bary) >= 1.001:
        raise ValueError("A traced point left its addressed triangle.")
    bary = np.clip(bary, 0.0, 1.0)
    return which, bary / bary.sum(1)[:, None]


def capture_bone(ctx, k, w):
    ctx.bone = k
    ids = np.flatnonzero(w[:, k] >= 0.01)
    if not len(ids):
        return None
    field = np.gradient(scalar(ctx.values, ctx.index, k))
    trace = follow(ctx, field, ctx.x[ids])
    tf, tb = anchors(ctx, ids, trace)
    points, _, faces = ctx.parts[k]
    anchor, axes = surface_frame(points, faces, tf, tb)
    offsets = np.einsum("ijk,ik->ij", axes, ctx.x[ids] - anchor)
    bindings = np.zeros((len(ids), 28))
    bindings[:, :6] = np.column_stack([faces[tf], tb])
    bindings[:, 15:18] = offsets
    return dict(point_ids=ids, targets=np.full(len(ids), k), weights=w[ids, k], bindings=bindings)
