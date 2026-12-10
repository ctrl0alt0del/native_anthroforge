"""Standalone hook authoring (specification_052 §6). Each operation is one undoable change.

Moving, following and deleting a hook use the shared control commands (`control.transform`,
`control.follow`, `control.delete`)."""

from dataclasses import replace
from typing import TYPE_CHECKING, Any

import numpy as np

from anthroforge.core.construction import Control
from anthroforge.core.graph_controls import parse
from anthroforge.core.hook_targets import require_hookable
from anthroforge.core.hooks import ElementRef, HookBinding, curve_part
from anthroforge.native import construction as native

from . import control_operations as controls
from . import dependencies as dep
from . import dependent_tasks, graph_hooks, graph_skin_cache, hookables, point_evaluation
from . import graph_proposals as proposals
from .control_frames import remember, stable_frame
from .object_frames import Frames

if TYPE_CHECKING:
    from .session import Session


def create(session: "Session", elements: list[dict[str, str]], name: str = "Hook") -> str:
    """A new hook at the elements' centroid, linking each with weight 1."""
    refs = element_refs(session, elements)
    centre = np.mean([element_position(session, r) for r in refs], axis=0)
    matrix = session.engine.transform([*centre.tolist(), 0, 0, 0, 1, 1, 1])
    bindings = tuple(HookBinding(r, bind=matrix) for r in refs)
    item = Control(name, "HOOK", matrix=matrix, bindings=bindings)
    key = controls.add(session, item)
    dependent_tasks.changed(session, {dep.Port(key, "control")})
    return key


def link(session: "Session", control: str, elements: list[dict[str, str]]) -> None:
    item = hook(session, control)
    frame, bound = stable_frame(session, item), {b.element for b in item.bindings}
    refs = element_refs(session, elements)
    added = tuple(HookBinding(r, bind=frame) for r in refs if r not in bound)
    controls.install(session, replace(item, bindings=(*item.bindings, *added)))
    controls.require_acyclic(session, item, "cannot move an object it follows")


def unlink(session: "Session", control: str, elements: list[dict[str, str]]) -> None:
    item, removed = hook(session, control), {ElementRef(**e) for e in elements}
    kept = tuple(b for b in item.bindings if b.element not in removed)
    controls.install(session, replace(item, bindings=kept))


def weight(session: "Session", control: str, element: dict[str, str], value: float) -> None:
    item, ref = hook(session, control), ElementRef(**element)
    if ref not in {b.element for b in item.bindings}:
        raise ValueError("This element is not bound to the hook.")
    bindings = tuple(replace(b, weight=value) if b.element == ref else b for b in item.bindings)
    controls.install(session, replace(item, bindings=bindings))


def update(session: "Session", control: str, **options: Any) -> None:
    if set(options) - {"name", "strength", "enabled"}:
        raise ValueError("A hook setting is one of name, strength and enabled.")
    controls.install(session, replace(hook(session, control), **options))


def rebind(session: "Session", control: str) -> None:
    """Capture the hook's current frame for every binding, so it no longer moves them."""
    item = hook(session, control)
    frame = stable_frame(session, item)
    bindings = tuple(replace(b, bind=frame) for b in item.bindings)
    controls.install(session, replace(item, bindings=bindings))


def follow(session: "Session", control: str, entity: str = "", part: str = "") -> None:
    """The hook follows an object, the graph control `part` of the graph SCP `entity`, or
    nothing, and stays where it is; following a control it moves itself is refused."""
    item = hook(session, control)
    world = stable_frame(session, item)
    followed = replace(item, follow=entity, follow_part=part)
    parent = Frames(session.engine, session.document, session.assets).parent(followed)
    local = native.matrix(session.engine, parent, world, relative=True)
    controls.install(session, remember(replace(followed, matrix=local), world))
    controls.require_acyclic(session, item, "cannot follow a control it moves")


def hook(session: "Session", control: str) -> Control:
    item = controls.editable(session, control)
    if item.kind != "HOOK":
        raise ValueError("Only a hook binds elements.")
    return item


def element_refs(session: "Session", elements: list[dict[str, str]]) -> list[ElementRef]:
    """Distinct hookable elements, refused before anything reads them."""
    refs = [ElementRef(**e) for e in elements]
    if not refs or len(set(refs)) != len(refs):
        raise ValueError("Link one or more distinct elements.")
    for ref in refs:
        require_hookable(ref, session.document.registry.records)
    return refs


def graph_control_position(session: "Session", item: Any, key: Any) -> tuple[float, ...]:
    """A graph control's point after its authored edit, in world coordinates."""
    asset = session.assets[proposals.source_key(item)]
    local = graph_skin_cache.frames(session.engine, asset, item.construction).frame(key)[:3, 3]
    world = graph_hooks.local_to_world(item)
    return tuple((world[:3, :3] @ local + world[:3, 3]).tolist())


def element_position(session: "Session", element: ElementRef) -> tuple[float, ...]:
    """The element's current world position, used to place a new hook."""
    item = session.document.object(element.target)
    if element.kind == "POINT":
        return point_evaluation.position(session.engine, session.document, item)
    if element.kind == "GRAPH":
        return graph_control_position(session, item, parse(element.part))
    point_id, part = curve_part(element.part)
    point = next(p for p in item.points if p.id == point_id)
    frame = Frames(session.engine, session.document).world(item.id)
    return hookables.transformed(frame, getattr(point, hookables.FIELDS[part]))
