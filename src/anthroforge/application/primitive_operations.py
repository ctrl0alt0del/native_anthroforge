"""The SCP construction inspection read."""

from dataclasses import asdict
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .session import Session


def inspect(session: "Session", entity: str) -> dict[str, Any]:
    from .construction_policy import topology_dependents

    item = session.document.entity(entity)
    return {
        "primitive": asdict(item.primitive) if item.primitive else None,
        "result": asdict(item.result),
        "topology_dependents": topology_dependents(session.document, entity),
    }
