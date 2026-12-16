"""Adaptive outline editing. All operations act on ordered guide points."""

from dataclasses import replace

import numpy as np

from . import guide_landmarks, guide_paint, membrane_field, membrane_geometry


def simplify(row, protected, tolerance):
    xyz = np.asarray(row, dtype=float)
    keep = {0, len(row)-1}
    keep.update(i for i, p in enumerate(row) if tuple(p) in protected)
    indices = sorted(keep)
    spans = list(zip(indices[:-1], indices[1:], strict=True))
    while spans:
        start, end = spans.pop()
        if end <= start + 1:
            continue
        peak, error = deviation(xyz[start:end+1])
        if error > tolerance:
            keep.add(start + peak)
            spans.extend([(start, start+peak), (start+peak, end)])
    return [row[i] for i in sorted(keep)]


def deviation(xyz):
    delta, axis = xyz[1:-1] - xyz[0], xyz[-1] - xyz[0]
    t = np.clip(delta @ axis / max(1e-24, axis @ axis), 0, 1)
    errors = np.linalg.norm(delta - t[:, None] * axis, axis=1)
    return int(errors.argmax()) + 1, errors.max()


def stations(row, route, guide):
    xyz = membrane_geometry.coordinates(guide, route)
    lengths = np.linalg.norm(np.roll(xyz, -1, axis=0)-xyz, axis=1)
    distances = np.r_[0., lengths.cumsum()]
    return np.interp(np.arange(len(row)), route.parameters, distances[:-1]), distances[-1]


def describe(row, route, guide, spacing_mm):
    positions = [p.hit.position for p in row]
    arc, total = stations(row, route, guide)
    handles = sparse(positions, arc, total, spacing_mm/1000)
    return [dict(id=p.id, position=p.hit.position, manual=p.manual, handle=i in handles)
            for i, p in enumerate(row)]


def sparse(xyz, arc, total, spacing):
    delta = xyz - np.roll(xyz, 1, axis=0)
    directions = delta / np.maximum(np.linalg.norm(delta, axis=1, keepdims=True), 1e-15)
    turns = np.sum(directions*np.roll(directions, -1, axis=0), axis=1)
    keep = set(np.flatnonzero(turns < .92))
    if not keep:
        keep.add(0)
    for i in range(len(arc)):
        distance = abs(arc[i] - arc[list(keep)])
        if np.minimum(distance, total-distance).min() >= spacing:
            keep.add(i)
    return keep


def modify(session, guide, item, action, loop=0, **args):
    rows = list(item.loops)
    edit_rows(session, guide, item, rows, loop, action, args)
    seed = item.guide_interior
    if "interior" in args:
        seed, = guide_landmarks.author_snap(session, [args["interior"]], item.support_layer)
    changed = replace(item, loops=tuple(rows), guide_interior=seed, routes=())
    return retrace(guide, item, changed)


def edit_rows(session, guide, item, rows, loop, action, args):
    layer = item.support_layer
    if not 0 <= loop < len(rows):
        raise ValueError("Select a boundary loop.")
    if action in ("add", "erase"):
        rows[loop] = brush(session, guide, item, loop, action, args)
    elif action == "hole":
        rows.append(hole(session, args, layer))
    elif action == "remove_hole" and loop:
        rows.pop(loop)
    else:
        rows[loop] = span(session, guide, item, loop, action, args)


def hole(session, args, layer):
    row = guide_paint.clean(args["positions"])
    if row[0] == row[-1]:
        row.pop()
    protected = set() if args.get("freehand") else set(row)
    chosen = guide_paint.faithful(session.document, session.resources, row, protected, layer, 0)
    return guide_paint.points(session.document, session.resources, chosen, layer, 0, protected)


def retrace(guide, original, changed):
    generation = original.routes[0].generation
    existing = dict(zip(original.loops, original.routes, strict=True))
    retained = spans(original)
    routes = tuple(existing.get(row) or rebuilt(guide, row, generation, retained) for row in changed.loops)
    return replace(changed, routes=routes)


def span(session, guide, item, loop, action, args):
    row = item.loops[loop]
    index = [p.id for p in row].index(args.get("point"))
    if action == "delete":
        return row[:index] + row[index+1:]
    if action == "insert":
        points = guide_paint.points(session.document, session.resources, [args["position"]], item.support_layer, 0)
        return row[:index+1] + points + row[index+1:]
    if action == "redraw":
        return redraw(session, row, index, args, item.support_layer)
    if action not in ("move", "grab", "smooth"):
        raise ValueError("Unknown boundary operation or invalid hole.")
    arc, total = stations(row, item.routes[loop], guide)
    distances = abs(arc-arc[index])
    return drag(session, row, index, np.minimum(distances, total-distances), action, args)


def redraw(session, row, index, args, layer):
    ordered = row[index:] + row[:index]
    stop = [p.id for p in ordered].index(args["end"])
    if not stop:
        raise ValueError("Choose two different endpoints.")
    xyz = [ordered[0].hit.position, *args["positions"], ordered[stop].hit.position]
    line = guide_paint.faithful(session.document, session.resources, guide_paint.clean(xyz), set(), layer, 0, False)
    points = guide_paint.points(session.document, session.resources, line[1:-1], layer, 0, set()) if len(line)>2 else ()
    return (ordered[0], *points, *ordered[stop:])


def drag(session, row, index, distances, action, args):
    radius = args.get("radius_mm", 40)/1000
    if radius <= 0 or not np.isfinite(radius):
        raise ValueError("Use a positive falloff radius.")
    weights = np.clip(1-distances/radius, 0, 1)
    if args.get("single", False):
        weights = (distances == 0).astype(float)
    xyz = np.asarray([p.hit.position for p in row])
    delta = movement(xyz, index, action, args)
    moved = xyz + delta * (weights**2 * (3-2*weights))[:, None]
    indices = np.flatnonzero(weights)
    hits = guide_landmarks.author_snap(session, moved[indices], row[index].hit.layer)
    updates = dict(zip(indices, hits, strict=True))
    return tuple(replace(p, hit=updates[i]) if i in updates else p for i, p in enumerate(row))


def movement(xyz, index, action, args):
    if action == "smooth":
        return (np.roll(xyz, 1, axis=0) + np.roll(xyz, -1, axis=0) - 2*xyz) / 4
    return np.asarray(args["position"]) - xyz[index]


def spans(item):
    collected = {}
    for row, route in zip(item.loops, item.routes, strict=True):
        for i, value in enumerate(route.parameters):
            j = int(value)
            pair = row[j], row[(j+1) % len(row)]
            collected.setdefault(pair, []).append((route.faces[i], route.weights[i], value-j))
    return collected


def rebuilt(guide, row, generation, retained):
    route = membrane_geometry.trace(guide, row, generation, 0)
    cells = []
    for i, value in enumerate(route.parameters):
        j = int(value)
        old = retained.get((row[j], row[(j+1) % len(row)]))
        if old is None:
            cells.append((route.faces[i], route.weights[i], value))
        elif value == j:
            cells.extend((f, w, t+j) for f, w, t in old)
    faces, weights, parameters = zip(*cells, strict=True)
    return replace(route, faces=faces, weights=weights, parameters=parameters)


def brush(session, guide, item, loop, action, args):
    radius = args.get("radius_mm", 40)/1000
    if radius <= 0 or not np.isfinite(radius):
        raise ValueError("Use a positive brush radius.")
    row, route = item.loops[loop], item.routes[loop]
    stroke = np.asarray(args.get("positions") or [args["position"]])
    xyz, arc, indices = sample_loop(guide, route, radius, len(row))
    amount = brush_weights(xyz, arc, swept(guide, stroke, radius), radius)
    vectors = push(guide, item, route, indices, xyz, brush_tangents(xyz, arc, radius), action)
    changed = xyz + vectors * amount[:, None]
    return redistribute(session, row, indices, amount, changed)


def swept(guide, stroke, radius):
    yield stroke[0]
    step = radius / 8
    for a, b in zip(stroke[:-1], stroke[1:], strict=True):
        gap = np.linalg.norm(a - b)
        if gap > step:
            path, _ = membrane_geometry.geodesic(guide, [a, b], False)
            xyz = path.array()[:, :3]
            length = np.linalg.norm(np.diff(xyz, axis=0), axis=1).sum()
            if length > 2 * gap + step:
                raise ValueError("Stroke crosses a fold. Trace the boundary in shorter strokes.")
            samples, _ = membrane_field.dense(xyz, np.arange(len(xyz)), max(step, length / 65536))
            yield from samples[1:-1]
        yield b


def sample_loop(guide, route, radius, count):
    vertices = membrane_geometry.coordinates(guide, route)
    trace = np.vstack((vertices, vertices[0]))
    lengths = np.linalg.norm(np.diff(trace, axis=0), axis=1)
    arc = np.r_[0., lengths.cumsum()]
    stations = np.interp(np.arange(count), route.parameters, arc[:-1])
    steps = min(65536, int(np.ceil(arc[-1]*6/radius)))
    positions = np.unique(np.r_[stations, np.linspace(0, arc[-1], steps, endpoint=False)])
    xyz = np.column_stack([np.interp(positions, arc, axis) for axis in trace.T])
    indices = np.interp(positions, arc, [*route.parameters, count])
    return xyz, np.r_[positions, arc[-1]], indices


def brush_weights(xyz, arc, stroke, radius):
    amount = np.zeros(len(xyz))
    for point in stroke:
        gaps = np.linalg.norm(xyz-point, axis=1)
        nearest = gaps.argmin()
        distance = np.abs(arc[:-1]-arc[nearest])
        distance = np.maximum(gaps, np.minimum(distance, arc[-1]-distance))
        amount = np.maximum(amount, np.clip(1-(distance/radius)**2, 0, 1)**2)
    if not amount.any():
        raise ValueError("Start the brush closer to the boundary.")
    return amount*radius*.45


def brush_tangents(xyz, arc, radius):
    # Measure across the footprint so a tiny interval cannot flip a concave offset.
    width = min(.75*radius, arc[-1]/4)
    ends = np.array([arc[:-1]-width, arc[:-1]+width]) % arc[-1]
    samples = np.stack([np.interp(ends, arc, np.r_[axis, axis[0]]) for axis in xyz.T], axis=-1)
    return samples[1]-samples[0]


def push(guide, item, route, indices, xyz, tangents, action):
    from .membrane_directions import projected

    sheet = membrane_geometry.clip(guide, item, 0)
    ids = np.searchsorted(route.parameters, indices, side="right")-1
    faces = guide.array(3)[np.asarray(route.faces)[ids]]
    a, b, c = guide.array(0)[faces].transpose(1, 0, 2)
    delta = np.cross(np.cross(b-a, c-a), tangents)
    unit = delta / np.maximum(np.linalg.norm(delta, axis=1, keepdims=True), 1e-20)
    probe = xyz + unit*1e-5
    outward = np.linalg.norm(projected(sheet, probe)[0]-probe, axis=1) > 5e-6
    return unit * (1 if action == "add" else -1) * np.where(outward, 1, -1)[:, None]


def redistribute(session, row, indices, amount, changed):
    original = {i: row[int(t)] for i, t in enumerate(indices) if t == int(t)}
    keep = {i for i, p in original.items() if p.manual or not amount[i]}
    start = next(iter(keep), 0)
    ids = [*range(start, len(changed)), *range(0, start+1)]
    editable = [i for i in ids if i in original or amount[i]]
    selected = simplify(changed[editable], {tuple(changed[i]) for i in keep}, .00025)[:-1]
    lookup = {tuple(changed[i]): i for i in editable}
    chosen = [lookup[tuple(p)] for p in selected]
    points = guide_paint.points(session.document, session.resources, selected, row[0].hit.layer, 0, set())
    return tuple(restored(i, p, original, amount) for i, p in zip(chosen, points, strict=True))


def restored(index, point, original, amount):
    if index not in original:
        return point
    previous = original[index]
    return replace(previous, hit=point.hit) if amount[index] else previous
