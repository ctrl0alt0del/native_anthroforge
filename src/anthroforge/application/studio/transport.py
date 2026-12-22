"""Move chart samples toward overhanging reference regions without re-triangulation."""
import igl
import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist

from .chart import basis, norm, orientation, simple


def shifted(chart, a, delta):
    z = (a - chart.origin) @ chart.axis
    return a + (1 + chart.divergence*z[:, None]) * (delta @ basis(chart.axis).T)


def planar(x):
    return np.column_stack((x, np.zeros(len(x))))


def votes(uv, f, rim, q, tree):
    d2, _, pos = igl.point_mesh_squared_distance(planar(q), planar(uv), f)
    outside = d2 > .05
    gap, i = tree.query(uv[rim])
    unit = max(.1, np.sqrt(igl.doublearea(planar(uv), f).sum() / len(q)))
    extra = gap > unit
    xi = np.vstack((pos[outside, :2], uv[rim][extra]))
    target = np.vstack((q[outside], q[i[extra]]))
    return xi, target - xi


def displacement(uv, x, delta, width):
    if not len(x):
        return np.zeros_like(uv)
    values = []
    for start in range(0, len(uv), 200):
        d2 = cdist(uv[start:start+200], x, "sqeuclidean")
        w = np.exp(-d2 / (2*width**2)) * norm(delta)[None, :]**2
        values.append((w @ delta) / (1 + w.sum(1, keepdims=True)))
    return np.vstack(values)


def step(uv, f, rim, change, floor):
    for ratio in (1., .5, .25, .125, .0625, .03125):
        moved = uv + ratio * change
        corners = moved[f].transpose(1, 0, 2)
        if (orientation(*corners) >= floor).all() and simple(moved[rim]):
            return moved
    return uv


def relax(a, f, chart, samples, passes):
    q = chart.project(samples)
    tree = cKDTree(q)
    base = uv = chart.project(a)
    rim = igl.boundary_loop(f)
    areas = orientation(*base[f].transpose(1, 0, 2))
    width = np.clip(np.sqrt(areas.sum() / 2) * .13, 6., 25.)
    for level in range(passes):
        x, delta = votes(uv, f, rim, q, tree)
        change = displacement(uv, x, delta, width * .85**level)
        uv = step(uv, f, rim, change, .2 * areas)
    return shifted(chart, a, uv - base)
