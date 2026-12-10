"""Copied children keep their binding: an origin or joint binding is relative to the parent, so
a child copied with its parent follows the copy unchanged. Until 0.5.2 surface bindings also
moved their material domain to the copied parent (milestone 3 stage D part 3)."""

from dataclasses import replace
from typing import Any


def branch(session: Any, copies: Any, mapping: Any) -> tuple[Any, ...]:
    lookup = {e.id: e for e in copies}
    originals = {mapping[e.id]: e for e in session.document.entities if e.id in mapping}
    return tuple(copied(row, originals, lookup, session) for row in copies)


def copied(row: Any, originals: Any, lookup: Any, session: Any) -> Any:
    if row.parent not in lookup:
        return replace(row, pose_receipt=None)
    original = originals[row.id].parent
    receipt = row.pose_receipt
    if receipt and receipt.parent == original:
        receipt = replace(receipt, parent=row.parent)
    return replace(row, pose_receipt=receipt)
