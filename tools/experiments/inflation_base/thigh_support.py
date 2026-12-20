"""Probe cumulative support on the right thigh of the six-batch BodyParts3D project."""
from pathlib import Path

import igl
import numpy as np
from chart import norm
from quality import crossings
from scipy.spatial import cKDTree

QUADS = (38928, 38932, 38934, 38930)
ADDUCTORS = (22456, 22459, 22450)
HIP = (22322, 22342)
LAYERS = {"bare": (), "longus": (22456,), "quads": QUADS, "medial": QUADS + ADDUCTORS,
          "all": QUADS + ADDUCTORS + HIP}


def source(folder, code):
    return igl.read_triangle_mesh(str(Path(folder)/f"FMA{code}.stl"))


def axis(femur, height):
    z = np.arange(410, 811, 50)
    slices = [femur[np.abs(femur[:, 2]-h) < 3] for h in z]
    if any(len(p) == 0 for p in slices):
        raise ValueError("Expected the right femur in the project frame, in millimetres")
    mid = np.array([.5*(p.min(0)+p.max(0)) for p in slices])
    xy = [np.interp(height, z, column) for column in mid.T[:2]]
    return np.column_stack([*xy, height])


def excess(mesh, start, direction, radius):
    tree = igl.AABB()
    tree.init(*mesh)
    rows = tree.intersect_ray(*mesh, start, direction)
    far = np.array([max((r[1] for r in row), default=0.) for row in rows])
    return np.maximum(0., far-radius)


def kernel(x, sigma):
    tree = cKDTree(x)
    weights = tree.sparse_distance_matrix(tree, 3*sigma, output_type="coo_matrix").tocsr()
    weights.data = np.exp(-.5*(weights.data/sigma)**2)
    return weights.multiply(1./weights.sum(1).A).tocsr()


def ramp(x):
    u = np.clip(x, 0., 1.)
    return u*u*(3.-2.*u)


def displacements(v, folder, sigma=8.):
    ids = np.flatnonzero((v[:, 0] < 0) & (v[:, 2] > 370) & (v[:, 2] < 850))
    x = v[ids]
    start = axis(source(Path(folder).parent.parent, 24474)[0], x[:, 2])
    radius = norm(x-start)
    direction = (x-start)/radius[:, None]
    shifts = {k: excess(source(folder, k), start, direction, radius) for k in LAYERS["all"]}
    weights = kernel(x, sigma)
    fade = ramp((x[:, 2]-370)/45)*ramp((850-x[:, 2])/75)*ramp(-x[:, 0]/45)
    for label, codes in LAYERS.items():
        lift = np.maximum.reduce([shifts[k] for k in codes]) if codes else np.zeros(len(x))
        moved = v.copy()
        moved[ids] += direction * (fade*(weights@lift))[:, None]
        yield label, moved


def validate(v, t):
    if igl.doublearea(v, t).min() <= 1.e-10 or crossings(v, t):
        raise ValueError("Invalid support geometry")
