"""Adaptive allocation using independent shape and axial flow errors."""

from dataclasses import dataclass, replace

import numpy as np
from scipy.spatial import cKDTree

from .construction import evaluate
from .geometry import interpolate, length, project, stations, unit
from .layout import Request, target
from .strips import resolve


@dataclass
class Sample:
    kind: str
    error: float
    limit: float
    part: int
    fraction: float
    point: tuple

    @property
    def ratio(self):
        return self.error / self.limit

    def report(self, parts):
        return dict(kind=self.kind, measured=self.error, tolerance=self.limit, sampled=True,
                    stroke=parts[self.part].index + 1, position=self.point, missed=self.ratio > 1)


def score(samples):
    return tuple(sorted((s.ratio for s in samples), reverse=True))


def angles(axes, flow):
    cosine = np.abs((unit(axes) * unit(flow)).sum(-1))
    return np.rad2deg(np.arccos(np.clip(cosine, 0, 1)))


def grid(request, part, holdout):
    fractions = np.linspace(0, 1, 17)
    if holdout:
        fractions = np.linspace(0, 1, 32)
    material, _, raised = target(request, part, fractions)
    return fractions, material, raised


def trace(candidate, group, count):
    paths = [candidate.resources.paths[candidate.document.object(c.id).result.asset] for c in group]
    result = []
    for path in paths:
        axis = stations(path.material)
        result.append(interpolate(axis, path.material, np.linspace(0, axis[-1], count)))
    return np.array(result)


def directions(request, candidate, index, layout, fractions):
    part = request.parts[index]
    rails = trace(candidate, candidate.groups[index], len(part.xyz))
    across = interpolate(layout, rails.reshape(len(rails), -1), fractions)
    interior = across.reshape(len(fractions), len(part.xyz), 3)
    nearest = cKDTree(part.xyz).query(interior)[1]
    error = angles(np.gradient(interior, axis=1), part.flow[nearest])
    return error, rails


def measurement(kind, errors, limit, index, fractions, points):
    i, j = np.unravel_index(errors.argmax(), errors.shape)
    where = tuple(points[i, j].tolist())
    return Sample(kind, float(errors[i, j]), limit, index, float(fractions[i]), where)


def errors(request, candidate, index, layout, data):
    fractions, material, raised = data
    projected, _, _ = project(candidate.mesh, raised, request.cancel)
    shape = length(projected - raised)
    flow, rails = directions(request, candidate, index, layout, fractions)
    i = np.searchsorted(fractions, layout).clip(max=len(fractions)-1)
    axes = stations(request.parts[index].xyz)
    knots = np.linspace(0, 1, rails.shape[1])
    actual = np.array([interpolate(knots, row, axes / axes[-1]) for row in rails])
    reference = target(request, request.parts[index], layout)[0]
    np.maximum.at(shape, i, length(actual - reference))
    position = measurement("shape", shape, request.options.tolerance, index, fractions, raised)
    direction = measurement("direction", flow, request.options.angle, index, fractions, material)
    return position, direction


def triangles(data, start):
    points = data[2]
    ids = np.arange(points.shape[0]*points.shape[1]).reshape(points.shape[:2]) + start
    left, right = ids[:-1], ids[1:]
    a, b, c, d = left[:, :-1], right[:, :-1], right[:, 1:], left[:, 1:]
    return np.stack([a, b, c, a, c, d], -1).ravel()


def reverse_error(request, candidate, grids):
    rows = [g[2].reshape(-1, 3) for g in grids]
    offsets = np.cumsum([0, *map(len, rows)])
    indices = np.concatenate([triangles(g, offsets[i]) for i, g in enumerate(grids)])
    faces = np.arange(0, len(indices)+1, 3)
    mesh = request.mesh.engine.create_mesh(np.vstack(rows), indices, faces)
    xyz = candidate.mesh.array(0)
    probes = np.vstack((xyz, xyz[candidate.mesh.array(3)].mean(1)))
    distances = length(project(mesh, probes, request.cancel)[0] - probes)
    where = probes[distances.argmax()]
    nearest = cKDTree(np.vstack(rows)).query(where)[1]
    group = int(np.searchsorted(offsets, nearest, side="right")) - 1
    fraction = grids[group][0][(nearest - offsets[group]) // grids[group][2].shape[1]]
    return Sample("shape", float(distances.max()), request.options.tolerance,
                  group, float(fraction), tuple(where.tolist()))


def measure(request, candidate, layout, grids):
    by_part = [errors(request, candidate, i, group, grids[i]) for i, group in enumerate(layout)]
    positions, directions = zip(*by_part, strict=True)
    shape = max(*positions, reverse_error(request, candidate, grids), key=lambda s: s.ratio)
    return shape, max(directions, key=lambda s: s.ratio)


def insert(layout, samples):
    worst = max(samples, key=lambda s: s.ratio)
    if worst.ratio < 1e-6:
        index = int(np.argmax([max(np.diff(group)) for group in layout]))
        interval = int(np.argmax(np.diff(layout[index])))
    else:
        index = worst.part
        values = layout[index]
        costs = np.abs((values[1:] + values[:-1]) / 2 - worst.fraction)
        interval = int(np.argmin(costs + 0.1 / np.diff(values) / len(values)**2))
    values = layout[index]
    middle = (values[interval] + values[interval + 1]) / 2
    return [*layout[:index], np.insert(values, interval + 1, middle), *layout[index + 1:]]


def budget(count, groups):
    size = groups * 2
    if count and count < size:
        raise ValueError(f"Choose at least {size} Fibers for the Membrane including branches.")
    return size, count or max(16, size + 8)


def trial(request, layout, grids):
    candidate = evaluate(request, layout)
    samples = measure(request, candidate, layout, grids)
    return score(samples), candidate, layout, samples


def alternatives(layout, samples):
    # Reallocate one interior rail, preserving both end boundaries of every part.
    worst = max(samples, key=lambda s: s.ratio)
    for index, values in enumerate(layout):
        if len(values) <= 2:
            continue
        gaps = values[2:] - values[:-2]
        remove = int(np.argmin(gaps)) + 1
        smaller = [*layout[:index], np.delete(values, remove), *layout[index + 1:]]
        yield insert(smaller, samples)
        if index == worst.part:
            yield [*layout[:index], np.linspace(0, 1, len(values)), *layout[index + 1:]]


def refine(request, best, grids):
    if best[0][0] <= 1:
        return best
    if best[3][1].ratio > 1 and any(s.flow for s in request.draft.strokes):
        steered = trial(replace(request, steer=True), best[2], grids)
        best = min(best, steered, key=lambda item: item[0])
    for layout in alternatives(best[2], best[3]):
        if all(np.array_equal(a, b) for a, b in zip(layout, best[2], strict=True)):
            continue
        candidate = trial(request, layout, grids)
        best = min(best, candidate, key=lambda item: item[0])
    return best


def search(request, grids):
    size, limit = budget(request.options.count, len(grids))
    layout = [np.array([0., 1.]) for _ in grids]
    best = None
    for count in range(size, limit + 1):
        current = trial(request, layout, grids)
        if request.options.count or best is None or current[0] < best[0]:
            best = current
        if done(request, count, best):
            break
        layout = insert(layout, current[3])
    return refine(request, best, grids)[1:3]


def done(request, count, best):
    if request.options.count:
        return count == request.options.count
    return best[0][0] <= 1 or count - sum(map(len, best[2])) >= 2


def fit(draft, options, payload, cancel):
    doc, resources = payload
    request = Request(doc, resources, draft, options, resolve(draft.strokes), cancel.handle)
    candidate, layout = search(request, [grid(request, p, False) for p in request.parts])
    samples = measure(request, candidate, layout, [grid(request, p, True) for p in request.parts])
    return candidate, tuple(s.report(request.parts) for s in samples)
