"""Construct local support solids from ordered contributors. Coordinates in mm."""
from itertools import pairwise

import igl
import numpy as np
from manifold3d import Error, Manifold, Mesh64

from .chart import norm, unit
from .quality import crossings


def scalar(value, low, high):
    value = float(value)
    if not low <= value <= high:
        raise ValueError(f'Choose a fill value between {low} and {high}.')
    return value


def vector(value, limit):
    if len(value) != 3:
        raise ValueError('Specify three fill coordinates.')
    return np.array([scalar(x, -limit, limit) for x in value])


def checked(solid):
    if solid.status() != Error.NoError or solid.is_empty() or solid.volume() <= 1e-5:
        raise ValueError('Empty or invalid fill solid. Check the contributors and cuts.')
    return solid


def arrays(solid):
    result = checked(solid).to_mesh64()
    return result.vert_properties[:, :3].copy(), result.tri_verts.astype(np.int64)


def solid_mesh(v, f):
    return checked(Manifold(Mesh64(v.copy(), f.astype(np.uint64))))


def group(row, sources):
    keys = row['sources']
    if not 1 <= len(keys) <= 64 or len(set(keys)) != len(keys):
        raise ValueError('Choose one or more distinct SCPs in each group.')
    if any(k not in sources for k in keys):
        raise ValueError('An SCP is unavailable at this checkpoint.')
    solid = checked(Manifold.hull_points(np.vstack([sources[k] for k in sorted(keys)])))
    if row.get('cut'):
        cut = row['cut']
        axis = ['X', 'Y', 'Z'].index(cut['axis'])
        sign = 1 if cut['above'] else -1
        normal = np.eye(3)[axis]*sign
        solid = solid.trim_by_plane(normal, sign*scalar(cut['at'], -5000, 5000))
    return arrays(solid)[0]


def section_frame(left, right):
    start, end = left.mean(0), right.mean(0)
    if norm(end-start) < .1:
        raise ValueError('Separate the group centres to define a section.')
    axis = unit(end-start)
    up = np.eye(3)[1 if abs(axis[2]) > .9 else 2]
    width = unit(np.cross(up, axis))
    return start, end, axis, np.stack((width, np.cross(axis, width)), axis=1)


def section(left, right, params):
    start, end, axis, basis = section_frame(left, right)
    t = scalar(params['position'], .05, .95)
    center = start + t*(end-start)
    hull = Manifold.hull_points(np.vstack((left, right)))
    clipped, _ = arrays(hull.trim_by_plane(axis, axis @ center))
    ring = clipped[abs((clipped-center) @ axis) < 1e-6]
    if len(ring) < 3:
        raise ValueError('No usable cross section at this position.')
    size = [scalar(params[k], .1, 3) for k in ('width', 'depth')]
    displacement = vector(params['offset'], 300)
    ring = ((ring-center) @ basis * size) @ basis.T + center + displacement
    # Give adjacent hulls a shared volume even at a floating-point slice.
    return np.vstack((ring-.05*axis, ring+.05*axis))


def bridge(left, right, link):
    rings = link.get('sections', [])
    positions = [scalar(r['position'], .05, .95) for r in rings]
    if len(rings) > 4 or any(b <= a for a, b in pairwise(positions)):
        raise ValueError('Use up to four sections in increasing order.')
    rows = [left, *(section(left, right, r) for r in rings), right]
    spans = [checked(Manifold.hull_points(np.vstack(pair))) for pair in pairwise(rows)]
    result = spans[0]
    for part in spans[1:]:
        result = checked(result + part)
    if len(result.decompose()) != 1:
        raise ValueError('The intermediate sections do not join.')
    return result


def spans(config, sources):
    rows, links = config['groups'], config['links']
    if not 2 <= len(rows) <= 10 or len(links) != len(rows)-1:
        raise ValueError('Choose 2–10 groups and one link between each pair.')
    groups = [group(row, sources) for row in rows]
    if not any(link['enabled'] for link in links):
        raise ValueError('Enable a link or use Clear fill.')
    for (a, b), link in zip(pairwise(groups), links, strict=True):
        if link['enabled']:
            yield bridge(a, b, link)


def guard(solid, rays):
    if len(rays) > 16:
        raise ValueError('Use at most 16 protected sight lines.')
    for ray in rays:
        start, end = (vector(p, 30000) for p in ray)
        if norm(end-start) < 1 or solid.ray_cast(start, end):
            raise ValueError('A protected opening is obstructed. Narrow or move the fill.')


def tessellate(span):
    if span.surface_area() > 2e6:
        raise ValueError('Limit the fill to a smaller area.')
    # Drop interior Boolean seams before refinement. Relax only the new
    # solid, so sampling the bridge never moves an original guide vertex.
    v, f = arrays(span.as_original().simplify(.25).refine_to_length(4.))
    graph = igl.adjacency_matrix(f).astype(float).tocsr()
    degree = np.asarray(graph.sum(1)).reshape(-1, 1)
    for _ in range(3):
        v = .5*v+.5*(graph @ v)/degree
    return solid_mesh(v, f)


def build(guide, config, sources):
    original = solid_mesh(*guide)
    result = original
    for span in spans(config, sources):
        result = checked(result + tessellate(span))
    if result.volume()-original.volume() < .01:
        raise ValueError('Fill is already inside this guide.')
    if len(result.decompose()) != 1 or result.genus() != original.genus():
        raise ValueError('Fill disconnected the exterior or changed its openings.')
    guard(original, config.get('openings', []))
    guard(result, config.get('openings', []))
    v, f = arrays(result)
    if not igl.is_vertex_manifold(f).all() or crossings(v, f):
        raise ValueError('The filled guide has a non-manifold join or intersection.')
    return v, f
