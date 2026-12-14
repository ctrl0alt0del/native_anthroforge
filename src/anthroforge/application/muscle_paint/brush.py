"""Capture physical-width strokes with explicit gaps and clipped brush edges."""

from dataclasses import replace

import numpy as np

from . import coverage, refinements, sampling
from .geometry import frame, length, resample, rows, unit
from .model import Stroke
from .neighborhood import project

MODES = ("directional", "add", "erase", "clearance", "redraw", "start", "end")


def ranges(valid, breaks):
    start = None
    for i, good in enumerate(valid):
        if start is not None and (not good or breaks[i]):
            if i - start > 1:
                yield slice(start, i)
            start = None
        if good and start is None:
            start = i
    if start is not None and len(valid) - start > 1:
        yield slice(start, len(valid))


def brush_normals(mesh, xyz, normals, width, cancel):
    # A center exactly on a ridge may alternate between incident material faces.
    _, side = frame(xyz, normals)
    probe = side * (width / 32)
    _, adjacent, _ = project(mesh, np.stack([xyz - probe, xyz + probe]), cancel)
    smooth = (adjacent * normals).sum(-1).min(0) > 0.5
    return unit(np.where(smooth[:, None], adjacent.sum(0), normals))


def breaks(xyz, width, sheets):
    step = length(np.diff(xyz, axis=0))
    return np.r_[False, sampling.long_steps(step, width) | (step < 1e-11) | (np.diff(sheets) != 0)]


def capture(mesh, stroke, view, cancel, preview=False):
    spacing = sampling.spacing(stroke.width, preview)
    requested = resample(stroke.points, spacing)
    xyz, normals, _ = project(mesh, requested, cancel)
    normals = brush_normals(mesh, xyz, normals, stroke.width, cancel)
    widths, sections, valid = coverage.footprint(mesh, xyz, normals, stroke.width, view,
                                                 cancel, preview)
    valid &= length(xyz - requested) <= stroke.width / 5
    sheets = sections.sheets(mesh)
    for part in ranges(valid, breaks(xyz, stroke.width, sheets)):
        result = replace(stroke, points=rows(xyz[part]), normals=rows(normals[part]),
                         widths=rows(widths[part]), sheet=int(sheets[part.start]))
        included = np.zeros_like(valid)
        included[part] = True
        yield result, sections.support(mesh, widths, included)


def gesture(mesh, segments, mode, width, separate, clearance, view, cancel, preview=False,
            *, validate=None):
    if mode not in MODES or not np.isfinite(width) or width <= 0 or not np.isfinite(clearance):
        raise ValueError("Choose a brush mode, a positive physical width and a finite clearance.")
    result, support = [], []
    for segment in sampling.paths(mesh, segments, width, view, cancel):
        stroke = Stroke(mode, segment, (), (), width, separate, clearance)
        for part, faces in capture(mesh, stroke, view, cancel, preview):
            if validate is not None:
                validate(faces)
            result.append(part)
            support.extend(rows(faces))
    return tuple(result), tuple(sorted(set(support)))


def edit(mesh, draft, strokes, support, mode, index, cancel=0):
    if not strokes or (mode == "clearance" and all(s.clearance == 0 for s in strokes)):
        return draft
    if mode in ("redraw", "start", "end"):
        updated = correct(draft.strokes, strokes, mode, index)
    elif mode == "directional":
        updated = draft.strokes + strokes
    else:
        support = ()  # Only the clipped result adds material support.
        updated = draft.strokes + refinements.on_ribbon(mesh, draft, strokes, cancel)
    if updated == draft.strokes:
        return draft
    faces = tuple(sorted(set(draft.support).union(support)))
    return replace(draft, strokes=updated, support=faces, revision=draft.revision + 1,
                   findings=(), ribbon=None)


def correct(existing, strokes, mode, index):
    if len(strokes) != 1 or not 0 <= index < len(existing) or existing[index].mode != "directional":
        raise ValueError("Select one directional stroke and draw one continuous correction.")
    old, new = existing[index], strokes[0]
    if old.sheet != new.sheet:
        raise ValueError("Draw the correction on the same connected guide surface.")
    if mode == "redraw":
        corrected = replace(old, flow=new.points)
    else:
        corrected = move_end(old, new, mode)
    return (*existing[:index], corrected, *existing[index + 1:])


def end_trim(old, new, start):
    points = np.array(old.points if start else old.points[::-1])
    if length(points[0] - new.points[0]) > max(old.width, new.width):
        raise ValueError("Start the adjustment on the selected end and drag along the guide.")
    tangent = points[1] - points[0]
    if (np.array(new.points[-1]) - points[0]) @ tangent <= 0:
        return 0
    distances = length(points - new.points[-1])
    nearest = int(np.argmin(distances))
    if nearest == len(points) - 1 or distances[nearest] > old.width:
        raise ValueError("Trim along the selected stroke without removing the opposite end.")
    return nearest + 1


def move_end(old, new, mode):
    start = mode == "start"
    trim = end_trim(old, new, start)

    def adjusted(values, replacement):
        extension = replacement[-1:] if trim else replacement[1:]
        if start:
            return (*extension[::-1], *values[trim:])
        return (*values[:len(values)-trim], *extension)

    return replace(old, points=adjusted(old.points, new.points),
                   normals=adjusted(old.normals, new.normals),
                   widths=adjusted(old.widths, new.widths))
