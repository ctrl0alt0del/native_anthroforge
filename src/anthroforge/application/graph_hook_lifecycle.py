"""Hook bindings on a bone's graph controls through structure edits (specification_052 Q33).

A Graph-stage edit keeps every binding, and every followed control, that survives (control
identities persist) and drops, with a report line, each one whose control is gone; a hook that
loses its followed control stays where it was. A Prepare-stage rebuild gives the bone a new raw
graph, whose identities mean other controls, so every binding and followed control moves to
the new control nearest the old one's rest position. Weights, bind transforms and a follower's
offset are kept; two bindings of one hook that land on one control merge into the first. The
changed hooks are
installed in the same document replacement as the bone, since a binding is valid only against
the construction it names.
"""

from dataclasses import replace
from typing import Any

import numpy as np

from anthroforge.core.entities import SCP
from anthroforge.core.graph_controls import parse
from anthroforge.core.hooks import HookBinding

from . import graph_proposals as proposals
from . import graph_skin_cache


def rebound(
    session: Any, item: SCP, previous: SCP | None = None
) -> tuple[dict[str, Any], list[str]]:
    """The document fields that drop or, after a rebuild from `previous`, move the hooks' hold
    on the bone's new construction `item`, and one report line per binding or follow changed."""
    changed, report = hooks_after(session.engine, session.document, session.assets, item, previous)
    session.scheduler.invalidate(set(changed))
    return document_fields(session, changed), report


def hooks_after(
    engine: Any, document: Any, assets: Any, item: SCP, previous: SCP | None = None
) -> tuple[dict[str, Any], list[str]]:
    """The hooks of `document` whose hold on `item` changes, by id, and their report lines;
    `assets` maps the bones' source keys to their assets (a worker passes its snapshot)."""
    present = set(proposals.construction(item).keys)
    targets = nearest(engine, assets, previous, item) if previous is not None else None
    changed: dict[str, Any] = {}
    report: list[str] = []
    for hook in document.controls:
        new, lines = hook_after(hook, item.id, present, targets)
        if lines:
            changed[hook.id], report = new, report + lines
    return changed, report


def with_hooks(document: Any, item: SCP, changed: dict[str, Any]) -> Any:
    """`document` with the new bone and the hooks bound to it, so a candidate is evaluated with
    them; a binding is valid only against the construction it names, so they change together."""
    entities = tuple(item if e.id == item.id else e for e in document.entities)
    controls = tuple(changed.get(c.id, c) for c in document.controls)
    return replace(document, entities=entities, controls=controls)


def hook_after(
    hook: Any, entity: str, present: set[Any], targets: dict[str, str] | None
) -> tuple[Any, list[str]]:
    """The hook with its bindings and followed control after the edit, and its report lines."""
    bindings, lines = moved(hook, entity, present, targets)
    follow, more = followed(hook, entity, present, targets)
    new = replace(hook, bindings=bindings, generation=hook.generation + 1, **follow)
    return new, lines + more


def followed(
    hook: Any, entity: str, present: set[Any], targets: dict[str, str] | None
) -> tuple[dict[str, Any], list[str]]:
    """The hook's follow fields after the edit (none when unchanged), and its report line."""
    part = hook.follow_part
    if hook.follow != entity or not part:
        return {}, []
    if targets is not None:
        return refollowed(hook.name, part, targets[part])
    if parse(part) in present:
        return {}, []
    world = hook.result.matrix or hook.matrix
    lost = f"{hook.name} no longer follows control {part}: the edit removed it."
    return {"follow": "", "follow_part": "", "matrix": world}, [lost]


def refollowed(name: str, part: str, new: str) -> tuple[dict[str, Any], list[str]]:
    if new == part:
        return {}, []
    return {"follow_part": new}, [
        f"{name} now follows control {new}, the nearest to {part} at rest."
    ]


def document_fields(session: Any, changed: dict[str, Any]) -> dict[str, Any]:
    controls = tuple(changed.get(c.id, c) for c in session.document.controls)
    return {"controls": controls} if changed else {}


def moved(
    hook: Any, entity: str, present: set[Any], targets: dict[str, str] | None
) -> tuple[tuple[HookBinding, ...], list[str]]:
    result: dict[Any, HookBinding] = {}
    lines = []
    for binding in hook.bindings:
        new = rebinding(binding, entity, present, targets)
        if new != binding:
            lines.append(line(hook.name, binding, new))
        if new is not None and new.element not in result:
            result[new.element] = new
    return tuple(result.values()), lines


def rebinding(
    binding: HookBinding, entity: str, present: set[Any], targets: dict[str, str] | None
) -> HookBinding | None:
    element = binding.element
    if element.kind != "GRAPH" or element.target != entity:
        return binding
    if targets is None:
        return binding if parse(element.part) in present else None
    return replace(binding, element=replace(element, part=targets[element.part]))


def line(name: str, before: HookBinding, after: HookBinding | None) -> str:
    part = before.element.part
    if after is None:
        return f"{name} no longer moves control {part}: the edit removed it."
    return f"{name} now moves control {after.element.part}, the nearest to {part} at rest."


def nearest(engine: Any, assets: Any, previous: SCP, item: SCP) -> dict[str, str]:
    """Per control of the old graph, the text of the new control nearest it at rest."""
    old = rest_points(engine, assets, previous, proposals.construction(previous).keys)
    new = rest_points(engine, assets, item, proposals.construction(item).keys)
    keys, points = list(new), np.array(list(new.values()))
    return {
        key.text(): keys[int(np.argmin(np.linalg.norm(points - point, axis=1)))].text()
        for key, point in old.items()
    }


def rest_points(engine: Any, assets: Any, item: SCP, keys: Any) -> dict[Any, Any]:
    """Each control's point with no authored edit, in the bone's local frame."""
    asset = assets[proposals.source_key(item)]
    rest = replace(proposals.construction(item), controls=())
    frames = graph_skin_cache.frames(engine, asset, rest)
    return {key: frames.frame(key)[:3, 3] for key in keys}
