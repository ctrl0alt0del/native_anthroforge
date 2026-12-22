"""Bounded secondary fold repair for a filled checkpoint. All field calculations use mm."""
import igl
import numpy as np
from igl.copyleft import cgal
from scipy.spatial import cKDTree

from anthroforge.native import construction
from anthroforge.native.mesh import NativeCancellation

from .studio.chart import norm

# Support radius, sampling pitch and repair limit from the mixed-support study.
RADIUS = 90.
PITCH = 3.
MAX_PASSES = 6


def contacts(points, xyz, faces):
    d, _, near, normals = igl.signed_distance(points, xyz, faces,
                                             igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)
    ids = np.flatnonzero(d > -.2)
    order = ids[np.argsort(-d[ids])]
    cells = np.round(near[order]/PITCH)
    chosen = order[np.unique(cells, axis=0, return_index=True)[1]]
    delta = points[chosen]-near[chosen]
    length = norm(delta)
    direction = normals[chosen].copy()
    active = length > 1e-9
    direction[active] = delta[active]/length[active, None]*np.sign(d[chosen[active], None])
    return near[chosen], direction, d[chosen]+.55


def spread(xyz, centers, direction, depth):
    tree = cKDTree(xyz)
    peak, total = np.zeros(len(xyz)), np.zeros_like(xyz)
    for start in range(0, len(centers), 128):
        part = cKDTree(centers[start:start+128])
        pairs = tree.sparse_distance_matrix(part, RADIUS, output_type='coo_matrix')
        ids = start+pairs.col
        weights = (1-(pairs.data/RADIUS)**2)**6 * depth[ids]
        np.maximum.at(peak, pairs.row, weights)
        np.add.at(total, pairs.row, direction[ids]*weights[:, None]**3)
    axis = total/np.maximum(1e-3, norm(total))[:, None]
    return .9*peak[:, None]*axis


def expand(guide, surface, cancel):
    v, f = surface
    points = np.vstack((v, v[f].mean(1), v[igl.edges(f)].mean(1)))
    xyz, faces = guide
    for _ in range(MAX_PASSES):
        if cancel and NativeCancellation.event(cancel).is_set():
            raise InterruptedError("Cancelled guide expansion.")
        centers, direction, depth = contacts(points, xyz, faces)
        if not len(centers):
            break
        xyz = xyz+spread(xyz, centers, direction, depth)
    return xyz


def repair(guide, xyz):
    # Give each connected group of folded faces a common local translation.
    origin, faces = guide
    pairs = cgal.remesh_self_intersections(xyz, faces, detect_only=True)[2]
    if not len(pairs):
        return xyz, False
    motion = xyz-origin
    for ids in clusters(faces[pairs].reshape(-1, 3)):
        gap = cKDTree(origin[ids]).query(origin)[0]
        b = np.clip(1-gap/12., 0, 1)
        motion += (motion[ids].mean(0)-motion)*(b*b*(3-2*b))[:, None]
    return origin+motion, True


def clusters(faces):
    from scipy.sparse.csgraph import connected_components

    ids, inverse = np.unique(faces, return_inverse=True)
    matrix = igl.adjacency_matrix(inverse.reshape(-1, 3))
    count, labels = connected_components(matrix, directed=False)
    if count > 64:
        raise ValueError('Too many folds in the guide. Revise the fill or placement.')
    for i in range(count):
        yield ids[labels == i]



def corrected(guide, rows, cancel, inspect):
    original = guide.array(0)*1000, guide.array(3)
    xyz, faces = original
    for row in rows:
        xyz = expand((xyz, faces), (row.mesh.array(0)*1000, row.mesh.array(3)), cancel)
    xyz, repaired = repair(original, xyz)
    result = construction.deformed(guide, xyz/1000, cancel)
    report = inspect(result)
    report["filled_expansion"] = dict(cluster_repair=repaired, passes_limit=MAX_PASSES)
    return result, report


def strict(mesh, bones, inspect, cancel, report):
    """A later skeletal batch requires strict containment even inside the transport tolerance."""
    points = np.vstack([v for v, _, _ in bones])*1000
    xyz, f = mesh.array(0)*1000, mesh.array(3)
    for _ in range(3):
        xyz = clear_contacts(points, xyz, f)
        result = construction.deformed(mesh, xyz/1000, cancel)
        checked = inspect(result)
        if checked["bones"].get("strict_valid", True):
            checked["filled_expansion"] = dict(report.get("filled_expansion", {}), strict_repair=True)
            return result, checked
    raise ValueError("The filled guide still intersects earlier bones. Revise the fill.")


def confirmed_outside(points, xyz, f, d):
    hits = np.flatnonzero(d > 0)
    # Near concave seams pseudo-normal signs can classify deep interior points as outside.
    if len(hits):
        hits = hits[np.abs(igl.winding_number(xyz, f, points[hits])) < .5]
    if not len(hits):
        raise ValueError("The filled guide crosses earlier geometry between samples.")
    return hits[np.argsort(-d[hits])[:32]]


def lower_contact(mesh, tissue, cancel, inspect):
    # Keep a local correction local. Expanding the entire lower sheet can fold this span.
    points = tissue.mesh.array(0) * 1000
    xyz = clear_contacts(points, mesh.array(0) * 1000, mesh.array(3), margin=.15)
    candidate = construction.deformed(mesh, xyz / 1000, cancel)
    checked = inspect(candidate)
    checked["filled_expansion"] = dict(lower_contact=tissue.key)
    return candidate, checked


def clear_contacts(points, xyz, f, margin=.001):
    d, _, nearest, normals = igl.signed_distance(points, xyz, f, igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)
    tree = cKDTree(xyz)
    result = xyz.copy()
    for i in confirmed_outside(points, xyz, f, d):
        local = tree.query_ball_point(nearest[i], 15.)
        distance = norm(xyz[local]-nearest[i])
        weights = (1-np.minimum(distance/15.,1.)**2)**2
        result[local] += (d[i]+margin)*weights[:,None]*normals[i]
    return result
