"""Copy complete typed records and source results without reevaluating their geometry."""

from dataclasses import replace
from typing import Any
from uuid import uuid4

from anthroforge.core import graph_records
from anthroforge.core.assembly import ImportProvenance
from anthroforge.core.entities import SCP, Attachment

from . import assembly_graph, assembly_selection, guide_layers, skin_assessment
from .assembly_candidate import Candidate


def selected(source: Any, keys: list[str], attached: bool, mappings: Any) -> Any:
    seeds = set(keys)
    supports = accepted_supports(source) if attached else {}
    while True:
        selection = assembly_selection.expand(source.document, sorted(seeds), supports)
        rows = assembly_graph.boundaries(source.document, selection)
        additions = assembly_graph.included_decisions(mappings, rows) - seeds
        if not additions:
            return selection, rows
        seeds |= additions


def accepted_supports(source: Any) -> dict[str, set[str]]:
    document = source.document
    if not document.registry.anatomy.keys() - document.index.entities.keys():
        return {}
    supports: dict[str, set[str]] = {}
    for parent, row in zip(document.guiding_surface.layers, document.guiding_surface.layers[1:]):
        if not skin_assessment.current(document, row.stage, guide_layers.inputs(document, row.id)):
            raise ValueError("Build the current guiding layers to include associated tissues.")
        if row.stage.data == parent.stage.data:
            continue
        data = source.metadata.get("skin_assets", {}).get(row.stage.data, {}).get("metadata", {})
        for key, owners in assembly_selection.physical_supports(data.get("fields", ())).items():
            supports.setdefault(key, set()).update(owners)
    return supports


def source_records(document: Any, selection: Any) -> dict[str, tuple[Any, ...]]:
    picked = set(selection.records)
    values = {  # The selection's records: a copied hook keeps only its selected bindings.
        name: tuple(selection.records[v.id] for v in getattr(document, name) if v.id in picked)
        for name in ("entities", "objects", "controls")
    }
    values.update(junctions=selection.junctions, driving_shortcuts=selection.drivers)
    values["shortcuts"] = selection.shortcuts
    formulas = {f.id for d in selection.drivers for f in d.formulas}
    values["formula_results"] = tuple(r for r in document.formula_results if r.formula in formulas)
    return values


def additions(document: Any, selection: Any, ids: Any, assets: Any) -> dict[str, tuple[Any, ...]]:
    return {
        key: graph_records.rewritten(rows, ids, assets)
        for key, rows in source_records(document, selection).items()
    }


def destination_parent(destination: Any, parent: str, required: bool) -> str:
    if not required:
        return ""
    if not destination.entities:
        if parent:
            raise ValueError("An empty anatomical hierarchy has no destination parent.")
        return ""
    parent = parent or next(e.id for e in destination.entities if not e.parent)
    destination.entity(parent)
    return parent


def hierarchy(values: Any, selection: Any, ids: Any, parent: str) -> None:
    roots = {ids[k] for k in assembly_graph.roots(selection)}
    if not roots:
        return
    group = SCP("Imported anatomy") if not parent and len(roots) > 1 else None
    parent = group.id if group else parent
    copied = tuple(root_parent(v, parent) if v.id in roots else v for v in values["entities"])
    values["entities"] = ((group,) if group else ()) + copied


def root_parent(item: SCP, parent: str) -> SCP:
    if item.parent == parent:
        return item
    return replace(
        item,
        parent=parent,
        attachment=Attachment(),
        pose_receipt=None,
        capture_parent_matrix=(),
        capture_parent_offset=(0.0, 0.0, 0.0),
    )


def provenance(source: Any, ids: Any, mappings: Any = ()) -> ImportProvenance:
    return ImportProvenance(
        str(uuid4()),
        str(source.document.id),
        source.document.revision,
        source.digest,
        source.document.name,
        tuple(sorted(ids.items())),
        tuple(mappings),
    )


def copy_closed(source: Any, destination: Any, keys: Any, engine: Any, cancel: Any) -> Candidate:
    from .assembly_preparation import prepare
    from .resources import Resources

    _, boundaries = selected(source, keys, False, {})
    if boundaries:
        raise ValueError("This graph has external references requiring mapping decisions.")
    return prepare(source, keys, {}, engine, (destination, Resources()), cancel)
