"""Independent, deterministic area samples for reference and reconstruction."""
import igl
import numpy as np
from igl.copyleft import cgal


def samples(p, f, size, seed):
    rng = np.random.default_rng(seed)
    w = igl.doublearea(p, f)
    ids = rng.choice(len(f), size, p=w / w.sum())
    bary = rng.dirichlet(np.ones(3), size)
    return np.einsum('bi,bij->bj', bary, p[f[ids]])


def shell(b, c, f):
    rim = igl.boundary_facets(f)[0]
    wall = np.column_stack((rim, (rim + len(b))[:, ::-1]))
    sides = np.vstack([wall[:, [0, 1, 2]], wall[:, [0, 2, 3]]])
    return np.vstack((b, c)), np.vstack((f[:, ::-1], f + len(b), sides))


def distances(samples, mesh):
    return igl.point_mesh_squared_distance(samples, *mesh)[0] ** .5


def error(src, dst, seed, size):
    d = distances(samples(*src, size, seed), dst)
    return np.r_[np.mean(d), np.percentile(d, [50, 95, 99]), d.max()]


def compare(src, dst, size=20000):
    return np.stack([error(src, dst, 2501, size), error(dst, src, 2502, size)])


def crossings(p, f):
    return len(cgal.remesh_self_intersections(p, f, detect_only=True)[2])


def volume(p, f):
    a, b, c = (p - p.mean(0))[f].transpose(1, 0, 2)
    return np.sum(a * np.cross(b, c)) / 6
