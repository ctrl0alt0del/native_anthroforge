"""Screen-space guide ink uses accepted paths and their displayed coordinate frames."""

import numpy as np

from anthroforge.application import curve_sources
from anthroforge.core.construction import Curve
from anthroforge.core.entities import SCP
from anthroforge.native import construction, scene
from anthroforge.native.components import transformed

from .inspection_visibility import project


def scene_guides(controller):
    for row in controller.path_model.active_rows():
        key = row["id"]
        if not row["visible"] or row.get("preview") or row.get("placeholder"):
            continue
        yield key, controller.path_model.leases.get(row["handle"]), tuple(row["matrix"]), False


def selected_guides(controller):
    key = controller.selection
    row = controller.scene_projection.records.get(key) or controller.construction.records.get(key)
    row = row or controller.mirror_records.get(key)
    if not row or key in controller.session.workspace.hidden:
        return
    source = row.get("mirror_source") or key
    item = controller.session.document.registry.records.get(source)
    if isinstance(item, Curve):
        if not controller.neighborhood.members or key in controller.neighborhood.members:
            asset = controller.session.resources.paths.get(row["asset"])
            yield key, asset.path if asset else None, tuple(row["matrix"]), True
    elif isinstance(item, SCP) and item.primitive and project(controller, row)["visible"]:
        yield from consumer_guides(controller.session, item, row)


def consumer_guides(session, item, row):
    body = scene.geometry_matrix(session.engine, row["matrix"], item.geometry_offset)
    for use in item.primitive.curves:
        if use.curve in session.workspace.hidden:
            continue
        curve = session.document.object(use.curve)
        local = curve_sources.use_frame(session.engine, session.document, use)
        frame = construction.matrix(session.engine, body, local)
        asset = session.resources.paths.get(curve.result.asset)
        yield curve.id, asset.path if asset else None, tuple(frame), True


def samples(engine, path, frame, closed):
    source = path.array()[:, :3]
    if len(source) > 160:
        source = source[np.linspace(0, len(source) - 1, 160, dtype=int)]
    if closed and len(source) > 1:
        source = np.vstack((source, source[:1]))
    return transformed(engine, source, frame).tolist() if len(source) else []


def outlines(controller):
    session = controller.session
    visible = scene_guides(controller) if "curves" not in session.workspace.hidden_categories else ()
    focused = list(selected_guides(controller))
    selected = {(key, frame) for key, _, frame, _ in focused}
    yield from (entry for entry in visible if (entry[0], entry[2]) not in selected)
    yield from focused


def descriptor(controller, entry):
    key, path, frame, focused = entry
    source = controller.mirror_records.get(key, {}).get("mirror_source", key)
    curve = controller.session.document.registry.records.get(source)
    closed = isinstance(curve, Curve) and curve.closed
    return (path, frame, closed), focused, getattr(curve, "name", "")


class GuideInk:
    def __init__(self):
        self.signature = ()
        self.cache = {}
        self.rows = []

    def update(self, controller):
        signature = tuple(descriptor(controller, entry) for entry in outlines(controller) if entry[1])
        if signature == self.signature:
            return False
        current = {}
        for stamp, _, _ in signature:
            if stamp not in current:
                current[stamp] = self.cache.get(stamp) or samples(controller.session.engine, *stamp)
        self.signature, self.cache = signature, current
        self.rows = [dict(points=current[key], focused=focus, closed=key[2], name=name)
                     for key, focus, name in signature]
        return True
