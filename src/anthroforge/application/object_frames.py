"""Resolve ordinary transform relationships across object types with one cycle guard.

A hook following a graph control reads that control's frame, which needs the graph assets:
given them (`graphs`), the frame is resolved live; without them, the hook's accepted frame
(`control_tasks` resolves and publishes it) stands in.
"""

from typing import Any

from anthroforge.core.entities import IDENTITY, SCP
from anthroforge.native.construction import matrix


class Frames:
    def __init__(self, engine: Any, document: Any, graphs: Any = None) -> None:
        self.engine, self.document, self.graphs = engine, document, graphs
        self.frames: dict[str, tuple[float, ...]] = {"": IDENTITY}
        self.visiting: set[str] = set()

    def world(self, key: str) -> tuple[float, ...]:
        if key in self.frames:
            return self.frames[key]
        if key in self.visiting:
            raise ValueError("Cyclic ordinary transform dependency.")
        self.visiting.add(key)
        try:
            frame = self.resolve(self.document.object(key))
            self.frames[key] = frame
            return frame
        finally:
            self.visiting.remove(key)

    def resolve(self, item: Any) -> tuple[float, ...]:
        if isinstance(item, SCP):
            return item.matrix
        if getattr(item, "follow_part", "") and self.graphs is None:
            return accepted(item)
        return matrix(self.engine, self.parent(item), item.matrix)

    def parent(self, item: Any) -> tuple[float, ...]:
        """The frame an object's own matrix is relative to."""
        if getattr(item, "follow_part", ""):
            from .graph_hooks import control_frame

            entity = self.document.entity(item.follow)
            return control_frame(self.engine, self.document, entity, self.graphs, item.follow_part)
        return self.world(getattr(item, "parent", "") or getattr(item, "follow", ""))


def accepted(item: Any) -> tuple[float, ...]:
    if not item.result.matrix:
        raise ValueError(f"{item.name} waits for the graph control it follows.")
    return tuple(item.result.matrix)
