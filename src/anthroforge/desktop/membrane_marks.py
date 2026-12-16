"""Depth-tested surface markings for direction trees and outline handles."""

import numpy as np
from PySide6.QtGui import QQuaternion, QVector3D

from anthroforge.application import membrane_directions, membrane_geometry


def unit(vector):
    return vector / max(1e-12, np.linalg.norm(vector))


def tile(start, end, normal, width, color, head=False):
    x = unit(end-start)
    y = unit(np.cross(normal, x))
    z = unit(np.cross(x, y))
    q = QQuaternion.fromAxes(QVector3D(*x), QVector3D(*y), QVector3D(*z))
    return dict(point=((start+end)/2).tolist(), length=float(np.linalg.norm(end-start)),
                width=float(width), color=color, head=head, rotation=[q.scalar(), q.x(), q.y(), q.z()])


def arrow_tiles(guide, arrow, width, lift):
    for edge in membrane_directions.edges(guide, arrow):
        head = edge.parent == 0 if arrow.reversed else edge.index not in arrow.parents
        xyz = edge.xyz[::-1] if arrow.reversed else edge.xyz
        faces = edge.faces[::-1] if arrow.reversed else edge.faces
        color = "danger" if edge.index in arrow.broken else "focus"
        for j, face in enumerate(faces):
            a, b, c = guide.array(0)[guide.array(3)[face]]
            normal = unit(np.cross(b-a, c-a))
            p, q = xyz[j:j+2] + normal*lift
            yield tile(p, q, normal, width, color)
        if head:
            yield tile(q - unit(q-p)*width*4, q, normal, width*4, color, True)


def markers(guide, item, rows, review, nodes=False):
    width = np.linalg.norm(np.ptp([p.hit.position for p in item.loops[0]], axis=0))*.011
    lift = max(width*.28, item.clearance_mm/1000+width*.28)
    tiles = [tile for arrow in item.arrows for tile in arrow_tiles(guide, arrow, width, lift)]
    lines = [membrane_geometry.coordinates(guide, route) for route in item.routes]
    handles = [dict(point=p["position"], color="text" if p["manual"] else "guideInk")
               for row in rows for p in row if p["handle"]]
    for arrow in item.arrows if nodes else ():
        handles.extend(dict(point=h.position, color="curvePointColor") for h in arrow.hits)
    for line in lines:
        tiles.extend(ribbon(guide, line, width*.45, "guideInk", lift))
    if review:
        return reviewed(guide, review, width, lift)
    return dict(tiles=tiles, handles=handles, size=float(width))


def ribbon(guide, line, width, color, lift):
    points = np.vstack((line, line[0]))
    yield from segments(guide, points[:-1], points[1:], width, color, lift)


def reviewed(guide, review, width, lift):
    points = np.asarray(review["positions"])
    a, b = np.asarray(review["edges"]).T
    tiles = list(segments(guide, points[a], points[b], width, "handleColor", lift))
    index = review.get("edge", -1)
    if 0 <= index < len(tiles):
        tiles[index]["color"] = "danger"
    tips = np.flatnonzero(np.bincount(np.r_[a, b]) == 1)
    root = review.get("root", -1)
    root = root if root in tips else next(iter(tips), None)
    handles = [dict(point=points[i].tolist(), color="curvePointColor" if i == root else "handleColor") for i in tips]
    return dict(tiles=tiles, handles=handles, size=float(width))


def segments(guide, a, b, width, color, lift):
    _, corners, _ = membrane_directions.projected(guide, (a+b)/2)
    first, second, third = guide.array(0)[corners].transpose(1, 0, 2)
    normals = np.cross(second-first, third-first)
    for p, q, n in zip(a, b, normals, strict=True):
        normal = unit(n)
        yield tile(p+normal*lift, q+normal*lift, normal, width, color)
