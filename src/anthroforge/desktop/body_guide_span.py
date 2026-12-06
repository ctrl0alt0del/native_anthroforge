"""Project the selected body's occupied guide interval through its native curve use."""

import numpy as np

from anthroforge.application import consumed_paths, control_operations
from anthroforge.application.component_buffers import curve_frame
from anthroforge.core.construction import cyclic
from anthroforge.native.components import transformed


def world_points(session, entity_id, piece_id):
    entity = session.document.index.entities.get(entity_id)
    pieces = getattr(entity and entity.primitive, "pieces", ())
    piece = next((p for p in pieces if p.id == piece_id), None)
    if not piece or piece.fit:
        return []
    paths = session.resources.paths
    definition = consumed_paths.definition(session.engine, session.document, entity, paths)
    curve = next(c for c in definition.curves if c.id == piece.curve)
    evaluator = control_operations.evaluation(session)
    evaluator.paths = paths
    samples = evaluator.curve(entity, curve, definition)[:, :3]
    frame = curve_frame(session, entity, curve)
    spans = intervals(samples, piece, cyclic(curve, definition))
    return [transformed(session.engine, span, frame).tolist() for span in spans]


def intervals(points, piece, closed):
    if closed:
        points = np.vstack((points, points[:1]))
    distances = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
    total = distances[-1]
    if total <= 1e-12:
        return []
    start = piece.position % total if closed else piece.position
    end = start + (min(piece.length, total) if closed else piece.length)
    spans = [(max(0.0, start), min(total, end))]
    if closed and end > total:
        spans.append((0.0, end - total))
    return [section(points, distances, a, b) for a, b in spans if b > a]


def section(points, distances, start, end):
    inside = distances[(distances > start) & (distances < end)]
    if len(inside) > 192:
        inside = inside[np.linspace(0, len(inside) - 1, 192, dtype=int)]
    positions = np.r_[start, inside, end]
    return np.column_stack([np.interp(positions, distances, axis) for axis in points.T])
