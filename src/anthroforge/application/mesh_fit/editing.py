"""One immutable replacement for each completed gesture."""

from dataclasses import replace

import numpy as np

from . import checkpoint, footprint, placement, review
from .model import Mark


def edit(session, draft, action, **args):
    if action in ("name", "visible", "mirror"):
        return properties(draft, action, args["value"])
    checkpoint.require(session, draft)
    if action == "regions":
        return review.select(draft, args["indices"])
    if draft.rig is None:
        raise ValueError("Prepare a closed part first.")
    changed = replace(draft, result=(), selected=(), review="")
    if action in ("mark", "level", "branch", "clear"):
        changed = outline(changed, action, **args)
    else:
        changed = transform(session, changed, action, **args)
    return checkpoint.remember(session.document, session.resources, changed)


def properties(draft, action, value):
    from ..operations import require_name

    if action == "name":
        return replace(draft, name=require_name(value))
    if not isinstance(value, bool):
        raise ValueError("Choose on or off.")
    return replace(draft, **{action: value})


def transform(session, draft, action, **args):
    guide = checkpoint.surface(session.resources, draft.target)
    pose = draft.pose
    if action == "move":
        pose = placement.move(guide, pose, args["point"])
    elif action == "transform":
        pose = placement.change(pose, **args)
    elif action == "dock":
        pose = placement.dock(guide, draft.rig, pose)
    elif action == "control":
        pose = placement.adjust(guide, draft.rig, pose, **args)
    else:
        raise ValueError("Choose a mesh fitting action.")
    return replace(draft, pose=pose, marks=draft.marks if pose.docked is not None else ())


def outline(draft, action, **args):
    if action == "level" and args["value"] in footprint.LEVELS:
        return replace(draft, level=args["value"])
    if action == "clear":
        return replace(draft, marks=())
    if action == "branch":
        index = int(args["index"])
        if not 0 <= index < len(draft.rig.lines):
            raise ValueError("Choose an existing branch.")
        return replace(draft, disabled=tuple(sorted(set(draft.disabled) ^ {index})))
    if action == "mark" and draft.pose.docked is not None:
        return mark(draft, **args)
    raise ValueError("Choose a valid outline correction after docking.")


def mark(draft, kind, point, radius_mm=5, axis=()):
    if kind not in ("keep", "remove", "tip", "project"):
        raise ValueError("Choose Keep, Remove, Project or Tip.")
    if len(axis) or kind == "project":
        axis = tuple(placement.unit(np.asarray(axis, float).reshape(3)))
    point = np.asarray(point, float).reshape(3)
    if not np.isfinite(point).all() or not 0 < radius_mm <= 100:
        raise ValueError("Choose a checkpoint position and radius up to 100 mm.")
    radius = .0015 if kind == "tip" else radius_mm / 1000
    return replace(draft, marks=(*draft.marks, Mark(kind, tuple(point), radius, axis)))
