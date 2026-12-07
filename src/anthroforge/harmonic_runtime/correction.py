import numpy as np

from .cones import NoOutwardRay
from .patch import fair, pairs, patch_vertices
from .separation import contact_set, update


def capture_seed(bundle, d, base, contacts):
    try:
        old = bundle(base)
    except NoOutwardRay as err:
        ids = d["f"][pairs(base, d["f"])].ravel()
        return None, np.unique(np.r_[ids, err.vertex])
    return old, contacts.defects(old)[0]


def regularize(bundle, d, base, old, ids, adj, lap):
    for rings in (4, 2, 7):
        mask = patch_vertices(adj, ids, rings)
        fixed = fair(base, mask, lap, d["x"])
        try:
            x = bundle(fixed)
        except NoOutwardRay:
            continue
        return x if old is None else np.where(mask[:, None], x, old)
    raise ValueError("could not regularize folded starting patch")


def relax_once(bundle, d, x, seed, adj, lap):
    mask = patch_vertices(adj, seed, 2)
    smooth = fair(x, mask, lap, d["x"])
    try:
        return np.where(mask[:, None], bundle(smooth), smooth)
    except NoOutwardRay:
        return x


def separate(d, contacts, adj, lap, x):
    for _ in range(30):
        rows, s, b = contact_set(contacts, x, d["x"], 0.003)
        if s + b == 0:
            break
        x = update(x, adj, lap, rows)
    return x


def relax(bundle, d, contacts, adj, lap, x):
    seed, si, bc = contacts.defects(x)
    for _ in range(5):
        if not len(seed):
            return x
        moved = relax_once(bundle, d, x, seed, adj, lap)
        next_seed, new_si, new_bc = contacts.defects(moved)
        if new_si + new_bc >= si + bc:
            break
        seed, si, bc = next_seed, new_si, new_bc
        x = moved
    return separate(d, contacts, adj, lap, x)


def solve(bundle, d, contacts, adj, lap, base):
    old, ids = capture_seed(bundle, d, base, contacts)
    if not len(ids):
        return old
    x = regularize(bundle, d, base, old, ids, adj, lap)
    return relax(bundle, d, contacts, adj, lap, x)
