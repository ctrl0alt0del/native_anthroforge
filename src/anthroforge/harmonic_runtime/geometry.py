import numpy as np


def normal(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-20)


def normals(x, f):
    t = x[f]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    result = np.zeros_like(x)
    for ids in f.T:
        np.add.at(result, ids, n)
    return normal(result)


def array_part(d, start, end):
    v, f = start
    w, g = end
    return d["a"][v:w], d["b"][v:w], d["faces"][f:g]


def bone_parts(d):
    for j in range(0, len(d["ranges"]) - 1, 2):
        start, mid, end = d["ranges"][j : j + 3]
        raw = array_part(d, start, mid)
        thick = array_part(d, mid, end)
        yield j // 2, raw
        if any(not np.array_equal(x, y) for x, y in zip(raw, thick, strict=True)):
            yield j // 2, thick


def coords(p, t):
    a, b, c = t.transpose(1, 0, 2)
    u, v, r = b - a, c - a, p - a
    normal = np.cross(u, v)
    den = (normal * normal).sum(1)
    beta = (np.cross(r, v) * normal).sum(1) / np.maximum(den, 1e-32)
    gamma = (np.cross(u, r) * normal).sum(1) / np.maximum(den, 1e-32)
    return np.column_stack((1 - beta - gamma, beta, gamma))


def raw(d):
    for k in range(0, len(d["ranges"]) - 1, 2):
        yield array_part(d, *d["ranges"][k : k + 2])
