"""The primary curve selection stays legible independently of scene visibility."""

import numpy as np

from anthroforge.core.construction import Curve
from anthroforge.native.components import transformed


def selected(controller):
    key = controller.selection
    if controller.neighborhood.members and key not in controller.neighborhood.members:
        return None
    row = controller.construction.records.get(key) or controller.mirror_records.get(key, {})
    curve = controller.session.document.registry.records.get(row.get("mirror_source", key))
    if not row or not isinstance(curve, Curve):
        return None
    asset = controller.session.resources.paths.get(curve.result.asset)
    return asset.path if asset else None, tuple(row["matrix"]), curve


def world_points(session, path, frame, curve):
    source = path.array()[:, :3] if path else np.array([point.position for point in curve.points])
    if len(source) > 512:
        source = source[np.linspace(0, len(source) - 1, 512, dtype=int)]
    if curve.closed and len(source) > 1:
        source = np.vstack((source, source[:1]))
    return transformed(session.engine, source, frame).tolist() if len(source) else []


class GuideInk:
    def __init__(self):
        self.signature = None
        self.selection = {}

    def update(self, controller):
        signature = selected(controller)
        if signature == self.signature:
            return False
        self.signature = signature
        self.selection = {}
        if signature:
            path, frame, curve = signature
            points = world_points(controller.session, path, frame, curve)
            self.selection = dict(
                points=points, closed=curve.closed, name=curve.name, accepted=bool(path)
            )
        return True
