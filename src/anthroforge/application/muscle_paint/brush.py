"""Capture physical-width strokes with explicit gaps and clipped brush edges."""

from dataclasses import replace

import numpy as np

from .geometry import frame, length, project, resample, rows, unit, visible
from .model import Stroke

MODES = ("directional", "add", "erase", "clearance", "redraw", "start", "end")


def footprint(mesh, xyz, normals, width, view, cancel):
    _, side = frame(xyz, normals)
    offsets = np.linspace(-width / 2, width / 2, 17)
    requested = xyz[:, None] + side[:, None] * offsets[None, :, None]
    hits, axes, corners = project(mesh, requested, cancel)
    valid = (axes * normals[:, None]).sum(-1) > 0.35
    valid &= length(hits - requested) <= width / 5
    valid &= visible(mesh, hits, view, cancel)
    left = np.logical_and.accumulate(valid[:, 8::-1], axis=1)
    right = np.logical_and.accumulate(valid[:, 8:], axis=1)
    widths = (np.c_[left.sum(1), right.sum(1)] - 1) * width / 16
    used = np.c_[left[:, :0:-1], right]
    return widths, corners.reshape(*used.shape, 3), used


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


def capture(mesh, stroke, view, cancel):
    requested = resample(stroke.points, stroke.width / 4)
    xyz, normals, _ = project(mesh, requested, cancel)
    normals = brush_normals(mesh, xyz, normals, stroke.width, cancel)
    widths, faces, used = footprint(mesh, xyz, normals, stroke.width, view, cancel)
    valid = (length(xyz - requested) <= stroke.width / 5) & used[:, 8]
    step = length(np.diff(xyz, axis=0))
    broken = (step > stroke.width / 2) | (step < 1e-11)
    broken |= (normals[1:] * normals[:-1]).sum(-1) < 0.35
    for part in ranges(valid, np.r_[False, broken]):
        result = replace(stroke, points=rows(xyz[part]), normals=rows(normals[part]),
                         widths=rows(widths[part]))
        yield result, faces[part][used[part]]


def gesture(mesh, segments, mode, width, separate, clearance, view, cancel):
    if mode not in MODES or not np.isfinite(width) or width <= 0 or not np.isfinite(clearance):
        raise ValueError("Choose a brush mode, a positive physical width and a finite clearance.")
    result, support = [], []
    for segment in segments:
        stroke = Stroke(mode, segment, (), (), width, separate, clearance)
        for part, faces in capture(mesh, stroke, view, cancel):
            result.append(part)
            support.extend(rows(faces))
    return tuple(result), tuple(sorted(set(support)))


def edit(draft, strokes, support, mode, index):
    if not strokes or (mode == "clearance" and all(s.clearance == 0 for s in strokes)):
        return draft
    if mode in ("redraw", "start", "end"):
        updated = correct(draft.strokes, strokes, mode, index)
    else:
        if mode != "directional" and not draft.strokes:
            raise ValueError("Paint the main direction first.")
        updated = draft.strokes + strokes
    if updated == draft.strokes:
        return draft
    faces = tuple(sorted(set(draft.support).union(support)))
    return replace(draft, strokes=updated, support=faces, revision=draft.revision + 1, findings=())


def correct(existing, strokes, mode, index):
    if len(strokes) != 1 or not 0 <= index < len(existing) or existing[index].mode != "directional":
        raise ValueError("Select one directional stroke and draw one continuous correction.")
    old, new = existing[index], strokes[0]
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
