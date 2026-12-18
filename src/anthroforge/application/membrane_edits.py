"""Shared authoring boundary for side-local Direct Membrane landmarks."""

from dataclasses import replace

from anthroforge.core.membranes import DirectMembrane

from . import tissue_operations


def editable(session, target, side):
    item = tissue_operations.tissue(session, target)
    source = session.document.object(item.source)
    available = ("a", "b") if item.both_sides else ("a",)
    if not isinstance(source, DirectMembrane) or side not in available:
        raise ValueError("Choose an available side of a Direct Membrane Tissue.")
    return item, source, getattr(item.parts[0], side)


def install(session, item, side, changed):
    if changed != getattr(item.parts[0], side):
        part = replace(item.parts[0], **{side: changed})
        tissue_operations.install_inflation(session, item, replace(item, parts=(part,)))
