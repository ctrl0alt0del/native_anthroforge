"""Review a destination mapping or include a conservative lower-anatomy closure."""

from dataclasses import dataclass, replace
from typing import Any

from anthroforge.core import guide_support
from anthroforge.core.tissues import TissueVCP

from . import assembly_layer_preview, guide_landmarks, guide_layer_edits
from .object_frames import Frames


@dataclass
class LayerMapping:
    guide: Any
    mapping: dict[str, str]
    project: bool


def used(selection: Any) -> set[str]:
    return {h.layer for item in selection.records.values() for h in guide_support.witnesses(item)}


def selection_keys(doc: Any, selection: Any, options: Any) -> set[str]:
    layers = used(selection)
    if not layers or options.get("guide_strategy") != "include_supports":
        return set()
    highest = max(doc.guiding_surface.index(key) for key in layers)
    lower = {row.id for row in doc.guiding_surface.layers[:highest]}
    muscles = {o.id for o in doc.objects if isinstance(o, TissueVCP) and guide_support.support(doc, o) in lower}
    return set(doc.index.entities) | muscles


def plan(p: Any) -> LayerMapping:
    guide, layers = p.destination.guiding_surface, used(p.selection)
    if not layers:
        return LayerMapping(guide, {}, False)
    strategy = p.options.get("guide_strategy")
    if strategy == "include_supports":
        return matching_depths(p, guide, layers)
    if strategy != "map":
        raise ValueError("Choose lower supporting anatomy or explicitly map the source guide layers.")
    mapping = dict(p.options.get("guide_layer_map", {}))
    if len(layers) == 1 and (key := p.options.get("destination_layer")):
        mapping = {next(iter(layers)): key}
    return mapped(p, guide, layers, mapping)


def mapped(p: Any, guide: Any, layers: Any, mapping: Any) -> LayerMapping:
    if not layers.issubset(mapping):
        raise ValueError("Choose one destination for every imported support layer.")
    mapping = {key: mapping[key] for key in layers}
    from .guide_layers import require_assignable
    for dest in mapping.values():
        require_assignable(p.destination, p.available, dest)
    for obj in p.selection.records.values():
        if isinstance(obj, TissueVCP):
            guide = guide.with_successor(mapping[guide_support.support(p.source.document, obj)])
    return LayerMapping(guide, mapping, True)


def matching_depths(p: Any, guide: Any, layers: Any) -> LayerMapping:
    source = p.source.document
    if source.guiding_surface.layers[0].prefix:
        raise ValueError("Map the imported constructions to concrete destination checkpoints.")
    highest = max(source.guiding_surface.index(key) for key in layers)
    for o in p.selection.records.values():
        if isinstance(o, TissueVCP):
            highest = max(highest, source.guiding_surface.index(guide_support.support(source, o)) + 1)
    while len(guide.layers) <= highest:
        guide = guide.with_successor(guide.layers[-1].id)
    return LayerMapping(guide, {key: guide.layers[source.guiding_surface.index(key)].id for key in layers}, False)


def record(p: Any, original: Any, changed: Any) -> Any:
    if not p.layer_mapping:
        return changed
    hits = guide_support.witnesses(changed)
    if not hits and getattr(changed, "support_layer", "") in p.layer_mapping.mapping:
        return replace(changed, support_layer=p.layer_mapping.mapping[changed.support_layer])
    if not hits or not p.layer_mapping.mapping:
        return changed
    layer = p.layer_mapping.mapping[hits[0].layer]
    p.mapping.changed.add(changed.id)
    if not p.layer_mapping.project:
        return guide_layer_edits.with_hits(changed, [replace(h, layer=layer) for h in hits])
    return project_record(p, original, changed, layer)


def project_record(p, original, changed, layer):
    points = assembly_layer_preview.source_positions(p, original)
    projected = guide_landmarks.snap(p.destination, p.available, points, layer=layer)
    frame = Frames(p.engine, p.source.document).world(original.id)
    return projected_source(changed, projected, frame)


def projected_source(item: Any, hits: Any, frame: Any) -> Any:
    import numpy as np

    from anthroforge.core.construction import Curve
    from anthroforge.core.points import Point

    from . import guided_knots

    updated = guide_layer_edits.with_hits(item, hits)
    inverse = np.linalg.inv(np.asarray(frame).reshape(4, 4))
    if isinstance(item, Curve):
        return replace(updated, points=tuple(guided_knots.placed(k, h, inverse) for k, h in zip(item.points, hits, strict=True)))
    if isinstance(item, Point):
        return replace(updated, position=tuple(inverse[:3, :3] @ hits[0].position + inverse[:3, 3]))
    return updated
