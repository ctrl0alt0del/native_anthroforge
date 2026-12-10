"""Persistent identities of graph SCP controls (architecture_052 A2), derived from the raw graph.

The raw graph never changes after Prepare, and rules already address its node ids. A key control
(an end or a junction) is named by its raw key node; a mid handle by its branch's two key nodes,
lower first, and its order along the branch from the lower node. Two branches between the same
key nodes (a loop) are told apart by `via`, the middle raw node of the branch's path; it is -1
for every other branch, so detail edits elsewhere never rename a handle.
"""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True, order=True)
class KeyControl:
    node: int

    def text(self) -> str:
        return f"k{self.node}"


@dataclass(frozen=True, slots=True, order=True)
class MidControl:
    node_a: int
    node_z: int
    ordinal: int
    via: int = -1

    def __post_init__(self) -> None:
        if self.node_a > self.node_z or self.ordinal < 0:
            raise ValueError("A mid handle names its lower key node first and a valid order.")

    def text(self) -> str:
        via = "" if self.via < 0 else f"~{self.via}"
        return f"m{self.node_a}-{self.node_z}{via}.{self.ordinal}"


ControlKey = KeyControl | MidControl


def parse(text: str) -> ControlKey:
    """The key whose text() is text."""
    try:
        if text.startswith("k"):
            return KeyControl(int(text[1:]))
        if text.startswith("m"):
            return _mid(text[1:])
    except ValueError as error:
        raise ValueError(f"Not a graph control identity: {text!r}.") from error
    raise ValueError(f"Not a graph control identity: {text!r}.")


def _mid(text: str) -> MidControl:
    branch, ordinal = text.rsplit(".", 1)
    nodes, _, via = branch.partition("~")
    node_a, node_z = nodes.split("-")
    return MidControl(int(node_a), int(node_z), int(ordinal), int(via) if via else -1)
