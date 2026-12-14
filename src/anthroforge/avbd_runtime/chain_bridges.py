"""Additional seed volumes between selected path prefixes. Never physical colliders."""
import numpy as np

from . import worker


def clipped(vertices, faces, point, normal):
    """Clip a convex padded hull at the continuous station, including cut-edge intersections."""
    offsets = (vertices - point) @ normal
    inside = offsets <= 0
    if inside.all():
        return vertices
    a, b = faces.ravel(), np.roll(faces, -1, axis=1).ravel()
    crossing = inside[a] & ~inside[b]
    a, b = a[crossing], b[crossing]
    fraction = offsets[a] / (offsets[a] - offsets[b])
    boundary = vertices[a] + fraction[:, None] * (vertices[b] - vertices[a])
    return np.vstack((vertices[inside], boundary))


def prefix(hulls, cut):
    slots = cut["slots"]
    points = [hulls[k][0] for k in slots[:-1]]
    end = clipped(*hulls[slots[-1]], cut["point"], cut["normal"])
    if len(end):
        points.append(end)
    if not points:
        raise ValueError("Fill does not meet the first hull. Increase the chain extent.")
    return np.vstack(points)


def add(node, values, groups, supports, density):
    if not node.bridges:
        return
    hulls = {support: mesh for mesh, support in values if isinstance(support, int)}
    partitions = {p.slots[0]: p.group for p in node.patches if len(p.slots) == 1}
    scales = {s: density[k] for k, s in supports.items() if isinstance(s, int)}
    for pair in node.bridges:
        slots = tuple(i for cut in pair for i in cut["slots"])
        points = np.vstack([prefix(hulls, cut) for cut in pair])
        solid = worker.module("regional_solid").hull(points)
        key, = solid.to_mesh64().run_original_id
        supports[key] = frozenset(slots)
        density[key] = max(scales[k] for k in slots)
        groups[partitions[slots[0]]].append(solid)
