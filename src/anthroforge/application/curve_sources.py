"""Shared authored curves and the frames their consumers read them in."""

from anthroforge.core.construction import Curve
from anthroforge.core.curve_uses import CurveUse
from anthroforge.core.document import Document
from anthroforge.native.construction import matrix
from anthroforge.native.mesh import GeometryEngine

from .object_frames import Frames


def source(document: Document, key: str) -> Curve:
    item = document.object(key)
    if not isinstance(item, Curve):
        raise ValueError("Construction source must be a curve or fiber.")
    return item


def world(engine: GeometryEngine, document: Document, key: str) -> tuple[float, ...]:
    return Frames(engine, document).world(key)


def use_frame(engine: GeometryEngine, document: Document, use: CurveUse) -> tuple[float, ...]:
    if use.mode == "SHAPE_ONLY":
        return use.matrix
    frame = world(engine, document, use.reference_frame)
    current = matrix(engine, frame, world(engine, document, use.curve), relative=True)
    delta = matrix(engine, use.bind_matrix, current, relative=True)
    return matrix(engine, use.matrix, delta)


def consumers(document: Document, curves: set[str]) -> set[str]:
    return set().union(*(document.registry.consumers.get(key, ()) for key in curves))
