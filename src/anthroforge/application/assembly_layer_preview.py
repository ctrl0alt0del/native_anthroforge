"""Inspect mapped geodesics and enclosed footprints before committing an import."""

import zipfile
from typing import Any

import numpy as np

from anthroforge.core import guide_support
from anthroforge.core.construction import Curve
from anthroforge.core.surfaces import Surface

from . import (
    assembly_resources,
    geodesic_evaluation,
    guide_correspondence,
    guided_patches,
    skin_storage,
)
from .object_frames import Frames


def source_positions(p: Any, original: Any) -> list[Any]:
    hits = guide_support.witnesses(original)
    stage = p.source.document.guiding_surface.layer(hits[0].layer).stage
    load_stage(p, stage, hits)
    return [guide_correspondence.resolve(stage, p.loaded, h, getattr(p.cancel, "handle", 0)).position for h in hits]


def load_stage(p: Any, stage: Any, hits: Any) -> None:
    missing = {stage.asset, *(h.asset for h in hits)} - p.loaded.meshes.keys()
    if not missing and stage.data in p.loaded.skin:
        return
    with zipfile.ZipFile(p.source.path) as archive:
        for key in missing:
            p.loaded.meshes[key] = assembly_resources.read_one(archive, p.source.metadata, p.engine, "meshes", key)
        if stage.data not in p.loaded.skin:
            row = p.source.metadata["skin_assets"][stage.data]
            p.loaded.skin[stage.data] = skin_storage.read_asset(archive, stage.data, row)


def assess(p: Any, candidate: Any) -> tuple[Any, ...]:
    if not p.layer_mapping.project:
        return ()
    doc = candidate.merge(p.destination)
    resources = p.available.snapshot()
    for field in resources.__dataclass_fields__:
        getattr(resources, field).update(getattr(p.resources, field))
    evidence = []
    for item in sorted(candidate.additions["objects"], key=lambda o: isinstance(o, Surface)):
        if guide_support.witnesses(item):
            evidence.append(compare(p, doc, resources, item))
    return tuple(evidence)


def compare(p: Any, doc: Any, resources: Any, item: Any) -> dict[str, Any]:
    original = next(o for key, o in p.selection.records.items() if p.ids[key] == item.id)
    before, after = samples(p, doc, resources, original, item)
    count = min(128, max(len(before), len(after)))
    return dict(owner=item.name, relationship="Guided footprint", layer=guide_support.identity(item),
                before=points(before, count), after=points(after, count))


def samples(p: Any, doc: Any, resources: Any, original: Any, item: Any) -> Any:
    cancel = getattr(p.cancel, "handle", 0)
    if isinstance(item, Curve):
        path = geodesic_evaluation.accepted_path(p.engine, doc, resources, item, cancel)
        resources.paths[item.result.asset] = path
        old = p.loaded.paths[original.result.asset].path.array()[:, :3]
        new = path.path.array()[:, :3]
    elif isinstance(item, Surface):
        old = p.loaded.meshes[original.result.asset].mesh.array(0)
        new = guided_patches.evaluate(p.engine, doc, resources, item, cancel).array(0)
    else:
        return source_positions(p, original), [h.position for h in guide_support.witnesses(item)]
    return world(p.engine, p.source.document, original, old), world(p.engine, doc, item, new)


def world(engine: Any, doc: Any, item: Any, xyz: Any) -> Any:
    frame = np.asarray(Frames(engine, doc).resolve(item)).reshape(4, 4)
    return xyz @ frame[:3, :3].T + frame[:3, 3]


def points(xyz: Any, count: int) -> list[Any]:
    indices = np.linspace(0, len(xyz) - 1, count, dtype=int)
    return [dict(point=str(i), position=list(xyz[key])) for i, key in enumerate(indices)]
