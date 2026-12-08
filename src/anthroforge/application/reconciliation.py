"""One reconciler for dependents bound to a changed parent (AF-45).

Parent-changing operations raise triggers and never decide what happens to the objects bound to
the parent. Each dependent type registers one strategy (`dependent_strategies`) that names the
parents its binding depends on, says whether the binding follows a set of triggers or needs a
reviewed recapture, and performs that recapture or a placement correction.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Protocol

from anthroforge.core.replacement_reviews import Change


class Trigger(Enum):
    SOURCE_REPLACED = "source_replaced"
    SURFACE_TOPOLOGY_CHANGED = "surface_topology_changed"


@dataclass(frozen=True)
class Recapture:
    """Owned worker inputs for one recapture: the document before the change (`original`),
    the document to capture against (`document`) and the resources new bindings go into."""

    engine: Any
    original: Any
    document: Any
    resources: Any
    cancel: int
    capture: Any = None


class Strategy(Protocol):
    description: str

    def owns(self, item: Any) -> bool: ...

    def parents(self, item: Any) -> frozenset[str]: ...

    def follows(self, item: Any, triggers: frozenset[Trigger]) -> bool: ...

    def recaptured(self, context: Recapture, item: Any, target: str) -> Any: ...

    def references(self, item: Any) -> dict[str, Any]: ...

    def placed(self, context: Recapture, item: Any, target: str, goals: Any) -> Any: ...


RECAPTURED = ("REBIND", "OWNER_BINDING")


def replaced(matching: bool) -> frozenset[Trigger]:
    """Triggers of a source replacement; matching topology keeps every surface binding."""
    if matching:
        return frozenset({Trigger.SOURCE_REPLACED})
    return frozenset({Trigger.SOURCE_REPLACED, Trigger.SURFACE_TOPOLOGY_CHANGED})


def strategy(item: Any) -> Strategy | None:
    from .dependent_strategies import REGISTERED

    return next((row for row in REGISTERED if row.owns(item)), None)


def required(item: Any) -> Strategy:
    owner = strategy(item)
    if owner is None:
        raise ValueError("Unsupported incoming replacement relationship.")
    return owner


def parents(item: Any) -> frozenset[str]:
    owner = strategy(item)
    return owner.parents(item) if owner else frozenset()


def dependents(document: Any, target: str) -> tuple[Any, ...]:
    """Every registered dependent whose binding depends on `target`."""
    return tuple(item for item in document.registry.records.values() if target in parents(item))


def follows(item: Any, triggers: frozenset[Trigger]) -> bool:
    return required(item).follows(item, triggers)


def assess(document: Any, target: str, triggers: frozenset[Trigger]) -> tuple[Change, ...]:
    """Reviewed recapture rows for the dependents of `target` that cannot follow."""
    return tuple(
        Change("rebind:" + item.id, item.id, "REBIND", required(item).description)
        for item in dependents(document, target)
        if not follows(item, triggers)
    )


def rebound(context: Recapture, item: Any, target: str) -> Any:
    return required(item).recaptured(context, item, target)


def placed(context: Recapture, item: Any, target: str, goals: Any) -> Any:
    return required(item).placed(context, item, target, goals)


def references(item: Any) -> dict[str, Any]:
    owner = strategy(item)
    return owner.references(item) if owner else {}


def recapture(
    context: Recapture, target: str, changes: Any
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Recaptured records for the approved rows, split into entities and other objects."""
    from . import object_revisions

    entities, objects = {}, {}
    for row in (row for row in changes if row.action in RECAPTURED):
        item = context.document.object(row.target)
        changed = rebound(context, item, target)
        if changed.id in context.document.index.entities:
            entities[changed.id] = changed
        else:
            objects[changed.id] = object_revisions.authored(item, changed)
    return entities, objects
