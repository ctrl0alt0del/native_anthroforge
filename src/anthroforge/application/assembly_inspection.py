"""Serializable assembly inventory and findings shared by desktop and headless clients."""

from dataclasses import asdict
from typing import Any

from anthroforge.core.object_registry import kind


def inventory(source: Any) -> list[dict[str, Any]]:
    if source is None:
        return []
    if source.document is None:
        from .assembly_manifest import inventory as manifest_inventory

        return manifest_inventory(source.metadata["document"])
    anatomy = source.document.registry.anatomy
    return [
        dict(id=k, name=v.name, kind=kind(v), anatomy=k in anatomy, parent=getattr(v, "parent", ""))
        for k, v in source.document.registry.records.items()
    ]


def describe(manager: Any) -> dict[str, Any]:
    source, value = manager.source, manager.preparation
    return dict(
        source=source.token,
        source_state=source.state,
        source_error=source.error,
        token=value.token,
        state=value.state,
        error=value.error,
        job_id=value.job or source.job,
        inventory=source.inventory,
        guide_layers=source_layers(source.source),
        variants=variant_inventory(source.source),
        **candidate_details(value.candidate),
    )


def source_layers(source: Any) -> list[Any]:
    if not source or not source.document:
        return []
    return [dict(id=row.id, number=i) for i, row in enumerate(source.document.guiding_surface.layers)]


def variant_inventory(source: Any) -> list[dict[str, Any]]:
    if source is None:
        return []
    if source.document is None:
        rows = source.metadata["document"].get("reconstruction", {}).get("variants", ())
        return [{key: r.get(key) for key in ("id", "name", "subjects", "checkpoint")} for r in rows]
    return [
        dict(id=v.id, name=v.name, subjects=v.subjects, checkpoint=v.checkpoint)
        for v in source.document.reconstruction.variants
    ]


def candidate_details(candidate: Any) -> dict[str, Any]:
    if candidate is None:
        return {}
    return dict(
        ready=candidate.ready,
        findings=list(candidate.findings),
        evidence=list(candidate.evidence),
        selection=candidate.selection,
        references=[asdict(r) for r in candidate.references],
        mappings=candidate.mappings,
        unresolved=sum(not r.target for r in candidate.references),
    )
