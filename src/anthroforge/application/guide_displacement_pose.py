"""Carry a displacement only when its material samples share the support's rigid motion."""
import json

import numpy as np

from anthroforge.core.guide_clearance import DISPLACEMENT_VERSION
from anthroforge.native import construction

from . import guide_attachment_motion as motion
from . import guide_layers
from .construction_policy import revisions


def same_material(resources, parent, step, rows, mesh):
    """A fresh audited displacement may still have the same downstream material."""
    if parent.id != step.predecessor or step.stage.construction_generation != step.id:
        return False
    if step.sources != tuple(row.key for row in rows):
        return False
    old = resources.meshes.get(step.stage.asset)
    if not old or old.mesh.counts[0] != mesh.counts[0]:
        return False
    return np.array_equal(old.mesh.array(3), mesh.array(3))


def transported(doc, resources, parent, step, rows, cancel):
    data = resources.skin.get(step.stage.data)
    if not parent.transported or parent.id != step.predecessor or not data:
        return None
    info = json.loads(data.metadata)
    source = resources.meshes.get(info.get("guide"))
    if not source or info["guide"] == parent.stage.asset or not compatible(doc, step, rows, info):
        return None
    guide = resources.meshes[parent.stage.asset].mesh
    frame = common_frame(source.mesh, guide, rows, data.arrays)
    if frame is None:
        return None
    shell = resources.meshes[step.stage.asset].mesh
    moved = construction.deformed(shell, motion.apply(frame, shell.array(0)), cancel)
    return moved, rotated_fields(data.arrays, frame, len(rows))


def compatible(doc, step, rows, info):
    if info.get("displacement_version") != DISPLACEMENT_VERSION:
        return False
    if tuple(row.key for row in rows) != step.sources:
        return False
    previous = {(r.owner, r.output): r.authored for r in step.stage.inputs}
    reads = revisions(doc, guide_layers.inputs(doc, step.id))
    return all(previous.get((r.owner, r.output)) == r.authored for r in reads)


def common_frame(source, guide, rows, arrays):
    if not np.array_equal(source.array(3), guide.array(3)):
        return None
    before, after = source.array(0), guide.array(0)
    if before.shape != after.shape:
        return None
    frame = motion.rigid(before, after)
    if not follows(frame, before, after):
        return None
    for i, row in enumerate(rows):
        if not follows_tissue(frame, arrays, i, row):
            return None
    return frame


def follows_tissue(frame, arrays, i, row):
    return (np.array_equal(arrays.get(f"tissue_faces{i}"), row.mesh.array(3))
            and follows(frame, arrays[f"tissue{i}"], row.mesh.array(0))
            and follows(frame, arrays[f"base{i}"], row.base))


def follows(frame, before, after):
    # Roundoff only. A changed material sample requires a new solve.
    tolerance = 512 * np.finfo(float).eps * max(1., np.max(np.abs(after)))
    return before.shape == after.shape and np.allclose(
        motion.apply(frame, before), after, rtol=0., atol=tolerance)


def rotated_fields(arrays, frame, count):
    result = {}
    for i in range(count):
        result[f"indices{i}"] = arrays[f"indices{i}"]
        result[f"motion{i}"] = arrays[f"motion{i}"] @ frame[:3, :3].T
    return result
