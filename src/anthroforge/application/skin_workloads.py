"""Skin admission uses resource metadata only, without preparing geometry on the UI thread."""

from dataclasses import dataclass
from typing import Any

from anthroforge.core import skin_sources
from anthroforge.core.results import geometry_asset
from anthroforge.core.scheduling import Workload


@dataclass(frozen=True)
class SkinWorkload(Workload):
    worker_threads: int = 0
    reuse: bool = False


def native_threads(workload: Workload) -> int:
    return workload.worker_threads if isinstance(workload, SkinWorkload) else 4


def counts(resources: Any, document: Any, source: Any) -> tuple[int, int, int]:
    item = document.object(source.owner)
    key = item.final_result.asset if source.kind == "TISSUE" else geometry_asset(item)
    asset = resources.meshes.get(key)
    return mesh_counts(asset.mesh) if asset else (0, 0, 0)


def mesh_counts(mesh: Any) -> tuple[int, int, int]:
    vertices, faces, corners, triangles, _ = mesh.counts
    return vertices, triangles, vertices * 24 + triangles * 24 + corners * 8 + (faces + 1) * 8


def base_counts(resources: Any, document: Any, sources: Any) -> list[tuple[int, int, int]]:
    keys = [document.object(s.owner).base_result.asset for s in sources if s.kind == "TISSUE"]
    return [mesh_counts(resources.meshes[key].mesh) for key in keys if key in resources.meshes]


def sizes_for(resources: Any, document: Any, sources: Any, builder: str) -> Any:
    sizes = [counts(resources, document, source) for source in sources]
    if builder == "AVBD":
        sizes.extend(base_counts(resources, document, sources))
    envelope = resources.meshes.get(document.guiding_surface.layers[-1].stage.asset)
    if envelope:
        sizes.append(mesh_counts(envelope.mesh))
    return sizes


def for_job(resources: Any, stage: str, intent: Any, document: Any) -> Workload:
    from dataclasses import replace

    if stage == "envelope":
        return SkinWorkload(worker_threads=1, reuse=True)
    estimate_for_builder = estimate(resources, document, intent.configuration.builder)
    if stage == "scp_guide" and intent.operation == "transport":
        extra = binding_workspace(resources, document, intent)
        return replace(estimate_for_builder, worker_threads=4, bytes=estimate_for_builder.bytes + extra)
    return estimate_for_builder


def binding_workspace(resources, document, intent):
    if intent.transport and intent.transport.fit_only:
        return 0
    rows = [row for row in document.guiding_surface.layers if row.rigidrbf]
    if not rows:
        return 0
    sources = [s for s in skin_sources.contributors(document) if s.kind == "SCP"]
    sizes = [counts(resources, document, source)[0] for source in sources]
    points = max((resources.meshes[r.stage.asset].mesh.counts[0] for r in rows
                  if r.stage.asset in resources.meshes), default=0)
    return 24 * max(sizes, default=0) ** 2 + 32 * points * len(sizes)


def estimate(resources: Any, document: Any, builder: str = "") -> SkinWorkload:
    from .skin_builder_registry import BUILDERS

    builder = builder or document.guiding_surface.draft_settings.backend
    sources = skin_sources.contributors(document)
    sizes = sizes_for(resources, document, sources, builder)
    return SkinWorkload(
        entities=len(sources),
        candidates=sum(row[0] for row in sizes),
        triangles=sum(row[1] for row in sizes),
        bytes=sum(row[2] for row in sizes),
        worker_threads=BUILDERS[builder].worker_threads,
    )
