"""Immutable numerical work contract shared by capture and the isolated interpreter."""

from dataclasses import dataclass

PROTOCOL = 7


@dataclass(frozen=True, slots=True)
class Patch:
    slots: tuple[int, ...]


@dataclass(frozen=True, slots=True)
class BuildNode:
    key: str
    required: str
    patches: tuple[Patch, ...]
    allow_alias: bool = True

    @property
    def slots(self):
        return tuple(i for patch in self.patches for i in patch.slots)

    def validate(self, seen, cursor):
        if not self.key or self.key in seen or self.required not in seen:
            raise ValueError("Invalid guide checkpoint dependency.")
        if len(self.patches) not in (1, 2) or any(not p.slots for p in self.patches):
            raise ValueError("Invalid guide patch count.")
        if len(self.patches) == 2 and len(self.slots) != 2:
            raise ValueError("Only independent single-surface patches can share a solve.")
        if any(type(i) is not int or i != cursor + j for j, i in enumerate(self.slots)):
            raise ValueError("Invalid guide patch coverage.")
        if not cursor and len(self.slots) != 1:
            raise ValueError("A multi-surface extension needs an existing guide checkpoint.")


@dataclass(frozen=True, slots=True)
class GuideBuildTree:
    nodes: tuple[BuildNode, ...]

    def validate(self, count):
        seen, cursor = {""}, 0
        for node in self.nodes:
            node.validate(seen, cursor)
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


def decode_node(row):
    patches = tuple(Patch(tuple(p["slots"])) for p in row["patches"])
    return BuildNode(row["key"], row["required"], patches, row["allow_alias"])


def verify_cursor(tree, state, rows):
    count = state["completed"]
    if type(count) is not int or not 1 <= count <= len(tree.nodes):
        raise ValueError("Invalid guide operation cursor.")
    node = tree.nodes[count - 1]
    expected = [r["id"] for r in rows[:node.slots[-1] + 1]]
    if node.key != state["key"] or expected != [r["entity"] for r in state["rows"]]:
        raise ValueError("Incomplete guide checkpoint coverage.")
    return count
