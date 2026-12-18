"""Depth-tested surface markings for direction trees and outline handles."""

import numpy as np
from PySide6.QtGui import QQuaternion, QVector3D

from anthroforge.application import membrane_directions, membrane_geometry

from .membrane_picking import Targets


def unit(vector):
    return vector / max(1e-12, np.linalg.norm(vector))


def tile(start, end, normal, width, color, head=False):
    x = unit(end-start)
    y = unit(np.cross(normal, x))
    z = unit(np.cross(x, y))
    q = QQuaternion.fromAxes(QVector3D(*x), QVector3D(*y), QVector3D(*z))
    return dict(point=((start+end)/2).tolist(), length=float(np.linalg.norm(end-start)),
                width=float(width), color=color, head=head, rotation=[q.scalar(), q.x(), q.y(), q.z()])


def arrow_tiles(guide, arrow, marks):
    width = marks.width
    for edge in membrane_directions.edges(guide, arrow):
        head = edge.parent == 0 if arrow.reversed else edge.index not in arrow.parents
        xyz = edge.xyz[::-1] if arrow.reversed else edge.xyz
        faces = edge.faces[::-1] if arrow.reversed else edge.faces
        color = "danger" if edge.index in arrow.broken else "focus"
        for j, face in enumerate(faces):
            a, b, c = guide.array(0)[guide.array(3)[face]]
            normal = unit(np.cross(b-a, c-a))
            p, q = xyz[j:j+2] + normal * marks.lift
            marks.add("arrow", (arrow.id, edge.index), *xyz[j:j+2], normal * marks.lift)
            yield tile(p, q, normal, width, color)
        if head:
            yield tile(q - unit(q-p)*width*4, q, normal, width*4, color, True)


def markers(guide, item, rows, review, action):
    width = np.linalg.norm(np.ptp([p.hit.position for p in item.loops[0]], axis=0)) * .011
    marks = Targets(width, max(0, item.clearance_mm / 1000) + width * .28)
    if review:
        return reviewed(guide, review, marks)
    tiles = [tile for arrow in item.arrows for tile in arrow_tiles(guide, arrow, marks)]
    for i, route in enumerate(item.routes):
        line = membrane_geometry.coordinates(guide, route)
        keys = [(i, rows[i][int(t)]["id"]) for t in route.parameters]
        tiles.extend(segments(guide, line, np.roll(line, -1, axis=0), marks, keys, "span"))
    handles = dots(guide, marks, handles_for(item, rows, action))
    return marks, dict(tiles=tiles, handles=handles, size=float(width))


def handles_for(item, rows, action):
    if action in ("Move node", "Remove branch"):
        for arrow in item.arrows:
            for index, hit in enumerate(arrow.hits):
                yield "node", (arrow.id, index), hit.position, "curvePointColor", False
    elif action in ("Grab", "Insert", "Delete", "Redraw", "Smooth", "Add", "Erase"):
        for i, row in enumerate(rows):
            for p in row:
                if p["handle"]:
                    color = "text" if p["manual"] else "guideInk"
                    yield "handle", (i, p["id"]), p["position"], color, False


def offsets(guide, points, lift):
    _, corners, _ = membrane_directions.projected(guide, np.asarray(points))
    a, b, c = guide.array(0)[corners].transpose(1, 0, 2)
    normals = np.cross(b - a, c - a)
    return normals * lift / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)


def dots(guide, marks, records):
    handles = []
    items = list(records)
    if not items:
        return handles
    shifts = offsets(guide, [row[2] for row in items], marks.lift)
    for (kind, key, point, color, root), shift in zip(items, shifts, strict=True):
        marks.add(kind, key, point, point, shift)
        handles.append(dict(point=(point + shift).tolist(), color=color, root=bool(root)))
    return handles


def pin_handles(guide, targets, marks, pins):
    records = (("pin", key, point, "curvePointColor", False) for key, point in pins)
    handles = dots(guide, targets, records)
    marks["handles"].extend(handles)
    marks["tags"] = [
        dict(point=h["point"], number=i, root=False) for i, h in enumerate(handles, 1)
    ]


def reviewed(guide, review, marks):
    points = np.asarray(review["positions"])
    a, b = np.asarray(review["edges"]).T
    tiles = list(segments(guide, points[a], points[b], marks, range(len(a)), "edge"))
    index = review["edge"]
    if 0 <= index < len(tiles):
        tiles[index]["color"] = "danger"
    root = review["root"]
    tips = (("tip", i, points[i], "curvePointColor" if i == root else "handleColor", i == root)
            for i in review["terminals"])
    tags = labels(guide, marks, points, review)
    return marks, dict(tiles=tiles, handles=dots(guide, marks, tips), tags=tags, size=float(marks.width))


def labels(guide, marks, points, review):
    ids = list(review["terminals"])
    if review["edge"] >= 0:
        ids.extend(i for i in review["edges"][review["edge"]] if i not in ids)
    if not ids:
        return []
    xyz = points[ids] + offsets(guide, points[ids], marks.lift)
    return [dict(point=p.tolist(), number=int(i + 1), root=i == review["root"])
            for p, i in zip(xyz, ids, strict=True)]


def warning(guide, conflict, marks):
    a, b = np.asarray(conflict).transpose(1, 0, 2)
    shifts = offsets(guide, (a + b) / 2, marks.lift + marks.width * .25)
    for p, q, shift in zip(a, b, shifts, strict=True):
        yield tile(p + shift, q + shift, unit(shift), marks.width * 1.8, "danger")


def segments(guide, a, b, marks, keys, kind):
    shifts = offsets(guide, (a + b) / 2, marks.lift)
    width, color = (marks.width, "handleColor") if kind == "edge" else (marks.width * .45, "guideInk")
    for p, q, shift, key in zip(a, b, shifts, keys, strict=True):
        marks.add(kind, key, p, q, shift)
        yield tile(p + shift, q + shift, unit(shift), width, color)
