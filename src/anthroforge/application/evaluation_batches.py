"""Batch pose outputs without contracting intervening geometry into a wait cycle."""

from collections import defaultdict

from anthroforge.core.document import Document
from anthroforge.core.results import Port

from . import dependencies


def groups(document: Document, targets: set[str]) -> list[set[str]]:
    original = dependencies.graph(document)
    outputs = {Port(key, "pose") for key in targets}
    levels: dict[Port, int] = {}
    valid = outputs & original.order.keys()
    relevant = valid | dependencies.closure(original, valid)
    for port in sorted(relevant, key=original.order.__getitem__):
        levels[port] = max(
            (levels[p] + int(port in outputs and p not in outputs) for p in original[port]),
            default=0,
        )
    batches: dict[int, set[str]] = defaultdict(set)
    for port in outputs:
        batches[levels.get(port, -1)].add(port.owner)
    return [batches[level] for level in sorted(batches)] or [set()]
