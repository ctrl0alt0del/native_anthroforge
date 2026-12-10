"""Reviewed changes needed when a replaced source loses indexed correspondence."""

from typing import Any

from anthroforge.core.replacement_reviews import Change

from . import reconciliation


def assess(document: Any, item: Any, matching: bool) -> tuple[Change, ...]:
    """The surface dependents that cannot follow a new topology; child SCPs follow by joint or
    origin and are never listed."""
    if matching:
        return ()
    return reconciliation.assess(document, item.id, reconciliation.replaced(matching))


def regions(rows: Any, target: str) -> tuple[Change, ...]:
    """Catalogue regions on the SCP surface, whose triangles name its old topology (Q49, C8).

    Regions are project metadata, so callers pass the rows they captured with the proposal."""
    text = "Region {} names triangles of the old surface; redefine it after the change."
    return tuple(
        Change("region:" + row.id, row.id, "REDEFINE", text.format(row.name))
        for row in rows
        if row.target == target and row.role == "SCP_GEOMETRY"
    )
