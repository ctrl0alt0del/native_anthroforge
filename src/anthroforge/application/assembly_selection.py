"""Import closure distinguishes required construction from external anatomical support."""

from dataclasses import dataclass, replace
from typing import Any

from anthroforge.core import graph_records, junctions
from anthroforge.core.entities import descendants
from anthroforge.core.mirroring import source as original


@dataclass(frozen=True)
class Selection:
    records: dict[str, Any]
    reasons: dict[str, str]
    junctions: tuple[Any, ...]
    drivers: tuple[Any, ...]
    shortcuts: tuple[Any, ...] = ()


def expand(document: Any, selected: list[str], supports: dict[str, set[str]] | None = None) -> Selection:
    records = document.registry.records
    seeds = {original(key) for key in selected}
    if not seeds or seeds - records.keys():
        raise ValueError("Select existing anatomy or construction to import.")
    reasons = {key: "Selected" for key in seeds}
    for key in tuple(seeds & document.index.entities.keys()):
        reasons.update({v: "SCP subtree" for v in descendants(document.entities, key) - seeds})
    if supports:
        associated = {key for key, targets in supports.items() if targets.intersection(reasons)}
        reasons.update({key: "Associated tissue" for key in associated - reasons.keys()})
    complete_sources(document, reasons)
    picked = with_hooks(document, {key: records[key] for key in reasons}, reasons)
    shared = selected_junctions(document, picked)
    return selection_records(document, picked, reasons, shared)


def with_hooks(document: Any, picked: dict[str, Any], reasons: dict[str, str]) -> dict[str, Any]:
    hooks = required_hooks(document, picked)
    reasons.update({key: "Hook of the selection" for key in hooks})
    return {**picked, **hooks}


def required_hooks(document: Any, picked: dict[str, Any]) -> dict[str, Any]:
    """Spec 9 (Q50): the hooks moving selected records, copied once with only those bindings."""
    hooks = {}
    for control in document.controls:
        kept = tuple(b for b in control.bindings if b.element.target in picked)
        if kept and control.id not in picked:
            hooks[control.id] = replace(control, bindings=kept)
    return hooks


def selection_records(document: Any, picked: Any, reasons: Any, shared: Any) -> Selection:
    wrappers = tuple(s for s in document.shortcuts if s.reference.target in picked)
    return Selection(picked, reasons, shared, selected_drivers(document, set(picked)), wrappers)


def complete_sources(document: Any, reasons: dict[str, str]) -> None:
    pending = list(reasons)
    groups = junctions.members(document.objects)
    while pending:
        key = pending.pop()
        item = document.object(key)
        required = {r.target for r in graph_records.references(item) if r.required}
        for target in required:
            additions = {ref.curve for ref in groups[target]} if target in groups else {target}
            for source in additions - reasons.keys():
                document.object(source)
                reasons[source] = "Required by " + item.name
                pending.append(source)


def selected_junctions(document: Any, records: dict[str, Any]) -> tuple[Any, ...]:
    shared = {r.target for item in records.values() for r in graph_records.references(item)}
    return tuple(row for row in document.junctions if row.id in shared)


def physical_supports(fields: Any) -> dict[str, set[str]]:
    supports: dict[str, set[str]] = {}
    for row in fields:
        if not row.get("contributors"):
            raise ValueError("An accepted tissue patch lacks SCP provenance. Select it explicitly.")
        tissue = row.get("owner") or row["key"].rsplit("/", 1)[0]
        supports.setdefault(tissue, set()).update(original(key) for key in row["contributors"])
    return supports


def selected_drivers(document: Any, selected: set[str]) -> tuple[Any, ...]:
    found = {
        d.id
        for d in document.driving_shortcuts
        if any(f.target.target in selected for f in d.formulas)
    }
    pending, index = list(found), {d.id: d for d in document.driving_shortcuts}
    while pending:
        driver = index[pending.pop()]
        for formula in driver.formulas:
            for entry in formula.inputs:
                if entry.driver in index and entry.driver not in found:
                    found.add(entry.driver)
                    pending.append(entry.driver)
    return tuple(d for d in document.driving_shortcuts if d.id in found)
