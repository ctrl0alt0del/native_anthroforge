"""Live Surface curve sources and no-jump consumer transform modes."""

from dataclasses import replace
from typing import TYPE_CHECKING

from anthroforge.core.curve_consumption import uses, with_uses
from anthroforge.core.curve_uses import CurveUse
from anthroforge.core.document import Document
from anthroforge.core.surfaces import Surface
from anthroforge.native.construction import matrix

from . import curve_sources

if TYPE_CHECKING:
    from .session import Session


def ancestors(document: Document, key: str) -> tuple[str, ...]:
    result = []
    while key and key not in result:
        result.append(key)
        item = document.object(key)
        key = getattr(item, "parent", "") or getattr(item, "follow", "")
    return tuple(result)


def bind(session: "Session", entity: Surface, key: str) -> CurveUse:
    curve = curve_sources.source(session.document, key)
    common = common_frame(session.document, entity, curve.parent)
    absolute = curve_sources.world(session.engine, session.document, key)
    frame = curve_sources.world(session.engine, session.document, common)
    local = matrix(session.engine, consumer_frame(session, entity), absolute, relative=True)
    bound = matrix(session.engine, frame, absolute, relative=True)
    return CurveUse(key, matrix=local, bind_matrix=bound, reference_frame=common)


def common_frame(document: Document, entity: Surface, source_parent: str) -> str:
    owners = set(ancestors(document, entity.parent)) | {entity.id}
    return next((p for p in ancestors(document, source_parent) if p in owners), "")


def consumer_frame(session: "Session", item: Surface) -> tuple[float, ...]:
    parent = curve_sources.world(session.engine, session.document, item.parent)
    return matrix(session.engine, parent, item.matrix)


def sampling(session: "Session", entity: str, curve: str, samples: int | None) -> None:
    from .construction_policy import require_topology_edit

    item, use = selected_use(session, entity, curve)
    changed = replace(use, samples=samples)
    if changed != use:
        require_topology_edit(session.document, entity)
        install_use(session, item, changed)


def selected_use(session: "Session", entity: str, curve: str) -> tuple[Surface, CurveUse]:
    from . import object_operations

    item = object_operations.editable(session, entity)
    use = next((u for u in uses(item) if u.curve == curve), None)
    if not isinstance(item, Surface) or use is None:
        raise ValueError("Consumer does not reference this curve.")
    return item, use


def install_use(session: "Session", item: Surface, changed: CurveUse) -> None:
    from . import object_operations

    sources = tuple(changed if u.curve == changed.curve else u for u in uses(item))
    object_operations.install(session, with_uses(item, sources))


def revised(before: Surface, after: Surface) -> Surface:
    from . import object_revisions

    return before if after == before else object_revisions.authored(before, after)


def rebound_use(session: "Session", use: CurveUse, mode: str) -> CurveUse:
    local = curve_sources.use_frame(session.engine, session.document, use)
    reference = curve_sources.world(session.engine, session.document, use.reference_frame)
    absolute = curve_sources.world(session.engine, session.document, use.curve)
    bound = matrix(session.engine, reference, absolute, relative=True)
    return replace(use, mode=mode, matrix=local, bind_matrix=bound)
