"""Retained bindings are worker inputs, never replacements for authored settings (CH-067).

A shortcut edit keeps each controlled SCP's binding from before the edit, so a shortcut-driven
transform resolves without recapture. The optional backsolve and descendant overrides left in
0.5.2 (milestone 3 stage D part 4); retention stays.
"""

from dataclasses import replace
from typing import Any


def contexts(document: Any, targets: set[str]) -> tuple[Any, ...]:
    return tuple(c for c in document.shortcut_edits if set(c.targets) & targets)


def protected(document: Any, targets: set[str]) -> set[str]:
    return {b.target for c in contexts(document, targets) for b in c.bindings}


def prepare(document: Any, entities: list[Any], targets: set[str]) -> list[Any]:
    """The entities with each retained binding in place of the authored attachment."""
    lookup = {v.id: v for v in entities}
    for context in contexts(document, targets):
        for binding in context.bindings:
            lookup[binding.target] = replace(lookup[binding.target], attachment=binding.attachment)
    return [lookup[v.id] for v in entities]


def restore(document: Any, entities: list[Any], targets: set[str]) -> list[Any]:
    lookup = {v.id: v for v in entities}
    touched = targets & protected(document, targets)
    return [restored(document, lookup, v) if v.id in touched else v for v in entities]


def restored(document: Any, lookup: Any, item: Any) -> Any:
    from .scp_surface_parents import receipt as spatial_receipt

    original = document.entity(item.id)
    restored_item = replace(item, attachment=original.attachment)
    if not item.parent or item.status != "ready":
        return restored_item
    receipt = spatial_receipt(document, restored_item, lookup[item.parent])
    if item.attachment != original.attachment:
        receipt = replace(receipt, effective=item.attachment)
    return replace(restored_item, pose_receipt=receipt)

