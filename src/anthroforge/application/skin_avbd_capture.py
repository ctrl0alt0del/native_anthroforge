"""Serialize the dispatched anatomy in the qualified AVBD worker's input format."""

import json
import struct
from pathlib import Path
from typing import Any

import numpy as np

from anthroforge.core.mirroring import MirrorInstance
from anthroforge.core.skin_avbd_settings import decode, patch_densities
from anthroforge.core.surface_references import SurfaceReference
from anthroforge.core.tissues import TissueVCP
from anthroforge.native import skin_capture, tissue_domain

from . import guide_build_plan, skin_stage_policy, surface_providers
from .skin_draft_build import DraftRequest

Stage = dict[str, Any]
SurfaceTable = dict[str, tuple[Any, Any, Any, int]]


def capture(engine: Any, document: Any, resources: Any, cancel: int = 0) -> Any:
    from . import skin_capture as sources

    rows = sources.sources(engine, document, resources, cancel)
    return capture_rows(engine, rows, cancel)


def capture_rows(engine: Any, rows: Any, cancel: int) -> Any:
    from . import skin_capture as sources

    policies = [(0.0, 0.0, row.identity.kind == "SCP") for row in rows]
    geometry = sources.geometry(engine, rows, policies, cancel)
    return sources.Capture(geometry, rows, None, ())


def identity(source: Any) -> str:
    return MirrorInstance(source.owner, source.instance).id if source.instance else source.owner


def indexed_surfaces(capture: Any) -> SurfaceTable:
    table = {}
    v, f = 0, 0
    for row in capture.sources:
        count, _, _, triangles, _ = row.mesh.counts
        vertices = capture.geometry.vertices[v : v + count]
        # Store a view and offset. Rebase only the surface currently being serialized.
        faces = capture.geometry.triangles[f : f + triangles]
        table[identity(row.identity)] = (row.identity, vertices, faces, v)
        v, f = v + count, f + triangles
    return table


def write_meshes(path: Path, meshes: Any) -> None:
    with path.open("wb") as stream:
        stream.write(struct.pack("<i", len(meshes)))
        for vertices, triangles, first in meshes:
            stream.write(struct.pack("<ii", len(vertices), len(triangles)))
            np.ascontiguousarray(vertices, dtype="<f8").tofile(stream)
            np.ascontiguousarray(triangles - first, dtype="<i4").tofile(stream)


def ordered_rows(plan: Stage, key: str, defaults: list[str]) -> list[Stage]:
    rows: list[Stage] = plan.get(key, [{"id": value} for value in defaults])
    selected, actual = {row["id"] for row in rows}, set(defaults)
    if selected != actual or len(rows) != len(actual):
        raise ValueError(
            f"AVBD {key} source mismatch. Missing {actual - selected}, extra {selected - actual}"
        )
    return rows


def stage_lists(document: Any, table: SurfaceTable, plan: Stage) -> tuple[list[Stage], list[Stage]]:
    bones, tissues = skin_stage_policy.ordered_sources(document, table)
    if not bones:
        raise ValueError("AVBD draft construction needs an SCP root.")
    rows = enclosure_rows(document, bones, plan)
    if table[rows[0]["id"]][0].kind != "SCP":
        raise ValueError("AVBD draft construction needs an SCP root.")
    skin_stage_policy.validate_developer_routes(document, rows, table)
    return rows, ordered_rows(plan, "muscles", tissues)


def enclosure_rows(document: Any, bones: Any, plan: Stage) -> list[Stage]:
    policies = dict(bones)
    result = []
    for row in ordered_rows(plan, "bones", list(policies)):
        key = row["id"]
        policy = policies[key]
        if len(row) == 1:
            result.append(dict(id=key, mode=policy.mode, mode_owner=policy.mode_owner))
        elif policy.mode_owner:
            raise ValueError(f"Developer plan conflicts with authored skin construction settings for {key}.")
        else:
            result.append(row)
    return result


def write_frame(folder: Path, root: Any, override: Any) -> None:
    if override is None:
        low, high = root.min(axis=0), root.max(axis=0)
        override = [*((low + high) * 0.5), np.linalg.norm(high - low)]
    frame = np.asarray(override, dtype="<f8")
    if frame.shape != (4,) or not np.isfinite(frame).all() or frame[3] <= 0:
        raise ValueError("AVBD normalization requires a finite XYZ center and positive scale.")
    frame.tofile(folder / "frame.bin")


def base_surface(request: DraftRequest, source: Any) -> Any:
    engine, cancel = request.engine, request.cancel
    ref = SurfaceReference(source.owner, "TISSUE_BASE", source.instance)
    provider = surface_providers.get(engine, request.document, request.resources.meshes, ref)
    mesh = provider.resource.mesh
    base = skin_capture.capture_sources(engine, [mesh], [0], [provider.frame], [(0, 0, 0)], cancel)
    return base.vertices, base.triangles, 0


def tissue_for_capture(request: DraftRequest, owner: str) -> TissueVCP:
    item = request.document.object(owner)
    if not isinstance(item, TissueVCP):
        raise ValueError(f"Expected a tissue contributor for {owner}.")
    if item.final_material and item.final_material.base != item.base_result.asset:
        raise ValueError(f"{item.name}: final material belongs to another base revision.")
    return item


def paired_base(request: DraftRequest, source: Any, target_faces: Any, vertices: Any) -> Any:
    base, faces, _ = base_surface(request, source)
    ref = SurfaceReference(source.owner, "TISSUE_FINAL", source.instance)
    assets = request.resources.meshes
    provider = surface_providers.get(request.engine, request.document, assets, ref)
    item = tissue_for_capture(request, source.owner)
    samples = tissue_domain.base_samples(provider.resource.mesh, base, request.cancel)
    if samples is not None:
        return samples, target_faces, 0
    if len(base) != len(vertices) or not np.array_equal(faces, target_faces):
        raise ValueError(f"{item.name}: missing base correspondence for the final tissue surface.")
    return base, faces, 0


def write_tissue(
    folder: Path, table: SurfaceTable, row: Stage, index: int, request: DraftRequest
) -> Stage:
    name = f"tissue-{index}"
    directory = folder / name
    directory.mkdir()
    source, vertices, triangles, first = table[row["id"]]
    base = paired_base(request, source, triangles - first, vertices)
    write_meshes(directory / "base.bin", [base])
    write_meshes(directory / "muscle.bin", [(vertices, triangles, first)])
    return dict(id=row["id"], name=name, assets=name, frames=row.get("frames", 63),
                source=skin_stage_policy.source_record(source))


def selected_plan(request):
    config = decode(request.document.guiding_surface.draft_settings.configuration("AVBD"))
    plan = json.loads(config.plan)
    if request.document.guiding_surface.combined_passes:
        sources = [row.identity for row in request.capture.sources]
        if issue := guide_build_plan.conflict(request.document, sources):
            raise ValueError(issue)
    if request.skeletal:
        plan.pop("muscles", None)
    return config, plan


def stage(folder: Path, request: DraftRequest) -> None:
    from .skeletal_volumes import source_volume
    config, plan = selected_plan(request)
    raw = indexed_surfaces(request.capture)
    table = {k: source_volume(request, v) for k, v in raw.items()}
    bones, tissues = stage_lists(request.document, table, plan)
    bones = skin_stage_policy.compile_steps(request, bones, table)
    steps, tree = compiled_inputs(request, bones, table, config, plan)
    write_frame(folder, table[steps[0]["id"]][1], plan.get("normalization"))
    if any(n["batch"] for n in tree["operations"]):
        write_raw(folder, raw, steps)
    write_meshes(folder / "bones.bin", [table[row["id"]][1:] for row in steps])
    muscles = [write_tissue(folder, table, row, i, request) for i, row in enumerate(tissues)]
    recipe = recipe_settings(request) | tree | dict(bones=steps, muscles=muscles)
    (folder / "recipe.json").write_text(json.dumps(recipe, allow_nan=False), encoding="utf-8")


def compiled_inputs(request, bones, table, config, plan):
    from . import guide_chain_capture

    rows = enclosure_steps(bones, table, config)
    steps, tree = guide_build_plan.compile_plan(request.document, rows, plan, config.batches)
    return guide_chain_capture.attach(request, steps, tree, config.batches)


def write_raw(folder, raw, steps):
    from .skin_avbd_identity import mesh_digests

    path = folder / "raw.bin"
    write_meshes(path, [raw[r["id"]][1:] for r in steps])
    for step, digest in zip(steps, mesh_digests(path), strict=True):
        step["raw_digest"] = digest


def enclosure_steps(rows: Any, table: SurfaceTable, config: Any) -> list[Stage]:
    overrides = patch_densities(config)
    owners = {key for b in config.batches for key in b.members}
    batched_root = bool(rows and table[rows[0]["id"]][0].owner in owners)
    steps = []
    for i, row in enumerate(rows):
        source = table[row["id"]][0]
        settings = {"material_length_ratio": config.material_length_ratio, **row.get("settings", {})}
        step = dict(route="follow") | row | dict(mesh_index=i, name=f"bone-{i}", settings=settings,
                                               source=skin_stage_policy.source_record(source))
        density = overrides.get(source.owner, config.patch_remesh_density)
        if (i or batched_root) and step["route"] == "follow" and density != 1:
            step["patch_remesh_density"] = density
        steps.append(step)
    return steps


def recipe_settings(request: DraftRequest) -> Stage:
    settings = decode(request.document.guiding_surface.draft_settings.configuration("AVBD"))
    return dict(frame="frame.bin", meshes="bones.bin", root_vertices=settings.root_vertices,
                bending_multiplier=settings.bending_multiplier, stop_motion=settings.stop_motion,
                remesh_quality_passes=settings.remesh_quality_passes, contact_cache_slots=request.contact_cache_slots)
