"""Prepare one selected graph; unresolved references remain explicit and repairable."""

from dataclasses import dataclass, field, replace
from typing import Any

from anthroforge.core import graph_records
from anthroforge.core.reconstruction import Reconstruction

from . import (
    assembly_bindings,
    assembly_copy,
    assembly_graph,
    assembly_guide, assembly_layer_preview, assembly_layers,
    assembly_mirrors,
    assembly_provenance,
    assembly_resources,
    assembly_result_state,
    assembly_snapshots,
)
from .assembly_candidate import Candidate, ReadSet, prepared, readset
from .assembly_mapping import Mappings
from .assembly_placement import Placement
from .resources import Resources


@dataclass
class Preparation:
    source: Any
    destination: Any
    available: Resources
    engine: Any
    cancel: Any
    options: dict[str, Any]
    selection: Any = None
    mapping: Any = None
    ids: dict[str, str] = field(default_factory=dict)
    assets: dict[str, str] = field(default_factory=dict)
    resources: Resources = field(default_factory=Resources)
    loaded: Resources = field(default_factory=Resources)
    values: dict[str, tuple[Any, ...]] = field(default_factory=dict)
    parent: str = ""
    evidence: tuple[dict[str, Any], ...] = ()
    saved_outputs: tuple[Any, ...] = ()
    reconstruction: Reconstruction = field(default_factory=Reconstruction)
    copy_reconstruction: bool = True
    identity_overrides: dict[str, str] = field(default_factory=dict)
    source_cache: Any = None
    layer_mapping: Any = None

    def run(self, keys: list[str]) -> Candidate:
        self.select(keys)
        self.copy()
        self.prepare_hierarchy()
        self.prepare_reconstruction()
        candidate = self.candidate()
        if candidate.ready:
            self.evidence = assembly_bindings.assess(self, candidate) + assembly_layer_preview.assess(self, candidate)
            assembly_provenance.rewrite(self)
            self.saved_outputs = assembly_provenance.outputs(self.values)
            assembly_result_state.mark(self)
        return prepared(self.candidate(), self.destination)

    def prepare_hierarchy(self) -> None:
        roots = assembly_graph.roots(self.selection)
        self.parent = assembly_copy.destination_parent(
            self.destination, self.options.get("parent", ""), bool(roots)
        )
        assembly_copy.hierarchy(self.values, self.selection, self.ids, self.parent)

    def select(self, keys: list[str]) -> None:
        mappings = self.options.get("mappings", {})
        attached = self.options.get("include_attached_tissues", False)
        self.selection, rows = assembly_copy.selected(self.source, keys, attached, mappings)
        extras = assembly_layers.selection_keys(self.source.document, self.selection, self.options) - self.selection.records.keys()
        if extras:
            self.selection, rows = assembly_copy.selected(self.source, sorted(set(keys) | extras), attached, mappings)
            self.selection.reasons.update({key: "Lower supporting anatomy" for key in extras})
        self.layer_mapping = assembly_layers.plan(self)
        self.load_selection(rows, mappings)

    def load_selection(self, rows: Any, mappings: Any) -> None:
        self.loaded = assembly_resources.load(
            self.source, self.selection, self.engine, self.cancel, self.source_cache
        )
        self.ids = assembly_graph.identities(self.selection, self.loaded)
        self.ids.update({k: v for k, v in self.identity_overrides.items() if k in self.ids})
        self.mapping = Mappings(self.source, self.destination, self.ids, mappings)
        assembly_mirrors.allocate(self.source.document, self.selection, self.ids)
        self.mapping.assess(tuple(row for row in rows if row.relationship != "mirror"))
        self.resources, self.assets = assembly_resources.transfer(self.loaded, self.ids)
        assembly_snapshots.retain(self)
        assembly_resources.restore_legacy_inputs(self)

    def prepare_reconstruction(self) -> None:
        from .assembly_reconstruction import copy

        if self.copy_reconstruction:
            self.reconstruction = copy(self)

    def copy(self) -> None:
        self.copy_records()
        self.mirrors()

    def copy_records(self) -> None:
        values = assembly_copy.source_records(self.source.document, self.selection)
        placement = Placement(self.engine, self.source.document, self.destination, self.mapping)
        for group, rows in values.items():
            self.values[group] = tuple(self.record(item, placement) for item in rows)
        self.resource_metadata(placement)

    def mirrors(self) -> None:
        document = self.source.document
        self.values["mirror_rules"] = assembly_mirrors.copy(document, self.selection, self.ids)
        self.values["shared_mirror_targets"] = assembly_mirrors.shared(document, self.ids)

    def record(self, item: Any, placement: Placement) -> Any:
        changed = graph_records.rewritten(item, self.ids, self.assets)
        if not hasattr(item, "id"):
            return changed
        changed = placement.apply(item, self.mapping.patch(item, changed))
        return assembly_layers.record(self, item, changed)

    def resource_metadata(self, placement: Placement) -> None:
        # Accepted path definitions own identities and relationships too.
        for key, path in self.loaded.paths.items():
            value = self.resources.paths[self.assets[key]]
            self.resources.paths[self.assets[key]] = replace(
                value, authored=self.record(path.authored, placement)
            )
        self.attachment_metadata()

    def attachment_metadata(self) -> None:
        for key, value in self.loaded.attachments.items():
            targets = tuple(
                replace(
                    t,
                    reference=self.mapping.surface(t.reference),
                    material_asset=self.assets[t.material_asset],
                )
                for t in value.targets
            )
            self.resources.attachments[self.assets[key]] = replace(value, targets=targets)

    def candidate(self) -> Candidate:
        return Candidate(
            self.values, self.resources,
            self.ids,
            self.provenance(),
            tuple(self.mapping.references),
            self.readset(),
            (*self.mapping.findings, *assembly_guide.omissions(self)),
            evidence=self.evidence,
            selection=self.selection.reasons,
            mappings=tuple(self.mapping.rows),
            reconstruction=self.reconstruction,
            guide_settings=assembly_guide.prepare(self),
            guide_layers=self.layer_mapping.guide.layers if self.layer_mapping and self.layer_mapping.mapping else (),
        )

    def provenance(self) -> Any:
        mapped = tuple((r.source_entity, r.target) for r in self.mapping.references if r.target)
        return replace(
            assembly_copy.provenance(self.source, self.ids, mapped), outputs=self.saved_outputs
        )

    def readset(self) -> ReadSet:
        targets = self.mapping.reads | ({self.parent} if self.parent else set())
        empty = bool(assembly_graph.roots(self.selection)) and not self.destination.entities
        if self.layer_mapping and self.layer_mapping.mapping:
            targets.add("guide_layers")
        if assembly_graph.roots(self.selection):
            targets.add("guide_settings")
        return readset(self.destination, targets, empty)


def prepare(
    source: Any, keys: Any, options: Any, engine: Any, payload: Any, cancel: Any
) -> Candidate:
    from . import assembly_manifest

    destination, available = payload
    if source.document is None:
        scene = assembly_manifest.document(source.metadata["document"], keys, options)
        source = replace(source, document=scene)
    return Preparation(source, destination, available, engine, cancel, options).run(keys)
