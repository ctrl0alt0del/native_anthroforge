"""Compose restart identities with accepted displacement instances, never with UI selection."""
import json

import numpy as np

from anthroforge.core.guide_clearance import Lengths

from . import guide_layers, guide_queue, guide_tissue_constraints
from . import skin_avbd_identity as identity


def continuation(request, bases):
    guide = request.document.guiding_surface
    prefix, tissue, order = [], [], {}
    for j, row in enumerate(getattr(guide, "layers", ())):
        if row.enclosure:
            i = len(prefix)
            if row.transported or i >= len(bases) or row.prefix != signature(bases[i], tissue):
                break
            prefix.append(row)
        elif not prefix or not guide_layers.valid_step(request.document, request.resources, j, row):
            raise ValueError("Build the pending tissue checkpoint before continuing.")
        else:
            tissue.append(row)
            order.setdefault(prefix[-1].action, []).append(row)
    return prefix, order


def signature(base, tissues):
    return identity.digest((base, [r.id for r in tissues])) if tissues else base


def prepare(folder, request, recipe, bases):
    from .skin_avbd_capture import write_meshes

    _, order = continuation(request, bases)
    if not order:
        return bases
    insertions = {}
    passes = []
    for key, steps in order.items():
        insertions[key] = [guide_queue.insertion(r.predecessor, members(r), r.fill) for r in steps]
        for row in steps:
            passes.append(dict(export(folder, request, row, write_meshes), after=key))
    recipe["displacements"] = passes
    (folder / "recipe.json").write_text(json.dumps(recipe, allow_nan=False), encoding="utf-8")
    return mixed_prefixes(guide_queue.compile_plan(recipe, insertions), bases, order)


def mixed_prefixes(plan, bases, order):
    prior, result = [], []
    for action in plan.actions:
        if not action.support:
            result.append(signature(bases[len(result)], prior))
            prior.extend(order.get(action.key, ()))
    return tuple(result)


def export(folder, request, row, write):
    path = folder / ("pass-" + row.id)
    path.mkdir()
    data = request.resources.skin[row.stage.data]
    if row.fill:
        return export_fill(path, request, row, data)
    validate_members(data, row.sources)
    xyz = request.resources.meshes[row.stage.asset].mesh.array(0)
    np.asarray(xyz, dtype="<f8").tofile(path / "positions.bin")
    for i in range(len(row.sources)):
        write_peer(path, data.arrays, i, write)
    frame = np.fromfile(folder / "frame.bin", "<f8")
    return dict(instance=row.id, support=row.predecessor, physical=row.count,
                members=row.sources, clearance=Lengths.from_extent(frame[-1]).clearance)


def members(row):
    if not row.fill:
        return row.sources
    return sorted({k for recipe in row.fills for g in json.loads(recipe)["groups"] for k in g["sources"]})


def export_fill(path, request, row, data):
    mesh = request.resources.meshes[row.stage.asset].mesh
    mesh.array(0).astype('<f8').tofile(path/"positions.bin")
    mesh.array(3).astype('<i4').tofile(path/"faces.bin")
    for key in ("vertex_origins", "parent_vertices", "face_contributors"):
        np.save(path/(key+".npy"), data.arrays[key], allow_pickle=False)
    return dict(instance=row.id, support=row.predecessor, physical=row.count,
                members=members(row), fill=True)


def validate_members(asset, members):
    fields = json.loads(asset.metadata)["fields"]
    if tuple(f["key"] for f in fields) != members:
        raise ValueError("Incomplete displacement checkpoint members.")


def write_peer(path, arrays, i, write):
    points, faces = guide_tissue_constraints.obstacle(arrays, i)
    write(path / f"obstacle{i}.bin", [(points, faces, 0)])
    for key in ("tissue", "base"):
        write(path / f"{key}{i}.bin", [(arrays[f"{key}{i}"], arrays[f"tissue_faces{i}"], 0)])
