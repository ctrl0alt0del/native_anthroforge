"""What the hook tools show (specification_052 §6, Q32, Q44): the hookable elements of a
selection, the hooks that could take them, and the hooks bound to an object.

A selection's elements are a picked graph control, the picked points or handles of a free
Curve, or else the whole object: every control of a graph SCP, every point of a free Curve, a
free Point. Anything `hook_targets` refuses is left out, so an empty list means nothing
hookable is selected.
"""

from typing import Any

from anthroforge.core.construction import Control, Curve
from anthroforge.core.hook_targets import require_hookable
from anthroforge.core.hooks import ElementRef, curve_part
from anthroforge.core.points import Point

PARTS = {"position": "point", "left": "left", "right": "right"}  # Component part to element.
HANDLES = {"point": "", "left": " left handle", "right": " right handle"}
NOUNS = {"GRAPH": "controls", "CURVE": "curve points and handles"}


def selection_elements(
    document: Any, selected: str, control: tuple[str, str] | None, components: list[Any]
) -> list[ElementRef]:
    """The elements a hook would bind for this selection, hookable ones only."""
    if control is not None:
        return hookable(document, [ElementRef("GRAPH", *control)])
    item = document.registry.records.get(selected)
    if item is None:
        return []
    return hookable(document, picked(item, components) or whole(item))


def picked(item: Any, components: list[Any]) -> list[ElementRef]:
    return [
        ElementRef("CURVE", item.id, f"{ref['point']}:{PARTS[ref['part']]}")
        for ref in components
        if ref.get("owner") == item.id and ref.get("point") and ref.get("part") in PARTS
    ]


def whole(item: Any) -> list[ElementRef]:
    construction = getattr(item, "construction", None)
    if construction is not None:
        return [ElementRef("GRAPH", item.id, key.text()) for key in construction.keys]
    if isinstance(item, Curve):
        return [ElementRef("CURVE", item.id, f"{p.id}:point") for p in item.points]
    return [ElementRef("POINT", item.id)] if isinstance(item, Point) else []


def hookable(document: Any, elements: list[ElementRef]) -> list[ElementRef]:
    records = document.registry.records
    return [element for element in elements if accepted(element, records)]


def accepted(element: ElementRef, records: Any) -> bool:
    try:
        require_hookable(element, records)
    except ValueError:
        return False
    return True


def hooks(document: Any) -> list[Control]:
    return [c for c in document.controls if c.kind == "HOOK"]


def hook_rows(document: Any, elements: list[ElementRef]) -> list[dict[str, Any]]:
    """Every hook, and whether it already binds all the given elements."""
    wanted = set(elements)
    return [
        dict(id=h.id, name=h.name, linked=bool(wanted) and wanted <= bound_elements(h))
        for h in hooks(document)
    ]


def bound_elements(hook: Control) -> set[ElementRef]:
    return {b.element for b in hook.bindings}


def bound_rows(document: Any, target: str) -> list[dict[str, Any]]:
    """The hooks bound to an object, each with its bindings of that object."""
    return [
        dict(id=h.id, name=h.name, strength=h.strength, enabled=h.enabled, elements=rows)
        for h in hooks(document)
        if (rows := element_rows(document, h, target))
    ]


def element_rows(document: Any, hook: Control, target: str = "") -> list[dict[str, Any]]:
    """A hook's bindings, of one target or of all, as rows with labels and weights."""
    return [
        dict(
            kind=b.element.kind,
            target=b.element.target,
            part=b.element.part,
            label=label(document, b.element),
            owner=owner_name(document, b.element.target),
            weight=b.weight,
        )
        for b in hook.bindings
        if not target or b.element.target == target
    ]


def subject(document: Any, elements: list[ElementRef]) -> str:
    """What a hook would bind, in words: "Control k4 of Forearm", "9 controls of Forearm"."""
    if not elements:
        return ""
    owners = ", ".join(sorted({owner_name(document, e.target) for e in elements}))
    if len(elements) == 1:
        return f"{label(document, elements[0])} of {owners}"
    noun = (
        NOUNS.get(elements[0].kind, "elements")
        if len({e.kind for e in elements}) == 1
        else "elements"
    )
    return f"{len(elements)} {noun} of {owners}"


def owner_name(document: Any, target: str) -> str:
    item = document.registry.records.get(target)
    return getattr(item, "name", target)


def label(document: Any, element: ElementRef) -> str:
    if element.kind == "GRAPH":
        return f"Control {element.part}"
    if element.kind == "POINT":
        return "Position"
    point, part = curve_part(element.part)
    item = document.registry.records.get(element.target)
    ids = [p.id for p in getattr(item, "points", ())]
    number = ids.index(point) + 1 if point in ids else 0
    return f"Point {number}{HANDLES[part]}"
