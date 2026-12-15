"""Immutable numerical work contract shared by capture and the isolated interpreter."""

from dataclasses import dataclass
from math import isfinite

PROTOCOL = 9


@dataclass(frozen=True, slots=True)
class Patch:
    slots: tuple[int, ...]
    group: int = 0


@dataclass(frozen=True, slots=True)
class BuildNode:
    key: str
    required: str
    patches: tuple[Patch, ...]
    allow_alias: bool = True
    dependencies: tuple[str, ...] = ()
    batch: dict | None = None
    bridges: tuple = ()

    @property
    def slots(self):
        slots = tuple(i for patch in self.patches for i in patch.slots)
        return tuple(sorted(slots)) if self.batch is not None else slots

    def validate(self, seen, cursor):
        if not self.key or self.key in seen or self.required not in seen:
            raise ValueError("Invalid guide checkpoint dependency.")
        if any(k not in seen for k in self.dependencies):
            raise ValueError("Missing guide batch prerequisite.")
        if not self.patches or any(not p.slots for p in self.patches):
            raise ValueError("Empty guide patch.")
        if any(type(i) is not int or i != cursor + j for j, i in enumerate(self.slots)):
            raise ValueError("Invalid guide patch coverage.")
        if self.bridges:
            verify_bridges(self)
        if self.batch is None:
            self.validate_ordinary(cursor)
        elif self.allow_alias or any(type(p.group) is not int or p.group < 0 for p in self.patches):
            raise ValueError("Invalid batch partition.")

    def validate_ordinary(self, cursor):
        if len(self.patches) not in (1, 2):
            raise ValueError("Invalid guide patch count.")
        if len(self.patches) == 2 and len(self.slots) != 2:
            raise ValueError("Only independent single-surface patches can share a solve.")
        if not cursor and len(self.slots) != 1:
            raise ValueError("A multi-surface extension needs an existing guide checkpoint.")


@dataclass(frozen=True, slots=True)
class GuideBuildTree:
    nodes: tuple[BuildNode, ...]

    def validate(self, count):
        seen, cursor = {""}, 0
        for node in self.nodes:
            node.validate(seen, cursor)
            verify_batch(node, node is self.nodes[-1])
            cursor += len(node.slots)
            seen.add(node.key)
        if not count or cursor != count:
            raise ValueError("Guide operations must cover every input exactly once.")
        return self

    @classmethod
    def read(cls, recipe):
        if recipe.get("protocol") != PROTOCOL:
            raise ValueError("Unsupported guide worker protocol.")
        rows = recipe["bones"]
        if len({r["id"] for r in rows}) != len(rows):
            raise ValueError("Duplicate guide input identity.")
        if any(r.get("mesh_index", i) != i for i, r in enumerate(rows)):
            raise ValueError("Out-of-order physical mesh table.")
        nodes = tuple(decode_node(row) for row in recipe["operations"])
        return cls(nodes).validate(len(recipe["bones"]))


def verify_bridges(node):
    individual = {p.slots[0] for p in node.patches if len(p.slots) == 1}
    for pair in node.bridges:
        if node.batch is None or len(pair) != 2:
            raise ValueError("Chain bridges require two paths in a batch.")
        used = set()
        for cut in pair:
            slots = cut["slots"]
            if not slots or any(type(i) is not int for i in slots):
                raise ValueError("Invalid bridge hull indices.")
            if not set(slots) <= individual - used or len(set(slots)) != len(slots):
                raise ValueError("Invalid bridge hull references.")
            used.update(slots)
            verify_cut(cut)


def verify_cut(cut):
    for vector in (cut["point"], cut["normal"]):
        if len(vector) != 3 or not all(map(isfinite, vector)):
            raise ValueError("Invalid chain station.")
    if not any(cut["normal"]):
        raise ValueError("Missing chain direction.")


def verify_batch(node, terminal):
    if node.batch is None:
        return
    keys = {"pitch", "level", "density", "edge", "sigma", "radius", "iterations", "relaxation", "frames"}
    if not isinstance(node.batch, dict) or set(node.batch) != keys:
        raise ValueError("Missing batch parameters.")
    if node.batch["frames"] != (18 if terminal else 0):
        raise ValueError("Invalid terminal batch solve policy.")


def decode_node(row):
    patches = tuple(Patch(tuple(p["slots"]), p.get("group", 0)) for p in row["patches"])
    return BuildNode(
        row["key"], row["required"], patches, row["allow_alias"],
        tuple(row.get("dependencies", ())), row.get("batch"), tuple(row.get("bridges", ())),
    )


def verify_cursor(tree, state, rows):
    count = state["completed"]
    if type(count) is not int or not 1 <= count <= len(tree.nodes):
        raise ValueError("Invalid guide operation cursor.")
    node = tree.nodes[count - 1]
    expected = [r["id"] for r in rows[:node.slots[-1] + 1]]
    if node.key != state["key"] or expected != [r["entity"] for r in state["rows"]]:
        raise ValueError("Incomplete guide checkpoint coverage.")
    return count
