"""Extend a warm surface with one hull over several independent physical inputs."""

from time import perf_counter

import numpy as np

from . import guide_ancestry, joint_enclosure, root_seed, worker


def joined_surface(meshes):
    offsets = np.cumsum([0, *(len(points) for points, _ in meshes[:-1])])
    vertices = np.concatenate([v for v, _ in meshes])
    indices = [f + offset for (_, f), offset in zip(meshes, offsets, strict=True)]
    return vertices, np.concatenate(indices).astype("<i4")


def prepare(run, slots, stage):
    local = worker.module("local_skin_stage")
    step = run.steps[slots[0]]
    pieces = [run.meshes[i] for i in slots]
    local.write_input(stage / "input.bin", run.meshes[: slots[-1] + 1])
    proposal = [*run.meshes[:slots[0]], joined_surface(pieces)]
    row = dict(folder=str(stage), wall={})
    root_seed.follow_extension(stage, run.stages.parent, proposal, row, step.patch_remesh_density)
    return pieces


def apply(run, slots, process):
    started = perf_counter()
    stage = run.root / f"patch-{slots[0]}-{slots[-1]}"
    stage.mkdir()
    pieces = prepare(run, slots, stage)
    obstacles = [*run.stages.obstacles, *pieces]
    frames = joint_enclosure.solve(stage, run, slots, process, obstacles)
    provenance(stage, run.stages.parent, pieces, slots)
    run.stages.parent, run.stages.obstacles = stage, obstacles
    joint_enclosure.record_group(run, slots, stage, frames, perf_counter() - started, "shared-hull")


def input_masks(pieces, slots):
    points = np.concatenate([v for v, _ in pieces])
    indices = np.repeat(slots, [len(v) for v, _ in pieces])
    unique, inverse = np.unique(points, axis=0, return_inverse=True)
    owners = np.zeros((len(unique), slots[-1] // 64 + 1), dtype="<u8")
    bits = np.left_shift(np.uint64(1), (indices % 64).astype("<u8"))
    np.bitwise_or.at(owners, (inverse, indices // 64), bits)
    return points, owners[inverse]


def hull_support(folder, pieces, slots):
    points, masks = input_masks(pieces, slots)
    ids = np.fromfile(folder / "source-vertices.bin", "<i4")
    faces = guide_ancestry.faces(folder)
    vertices = np.fromfile(folder / "latest.bin", "<f8").reshape(-1, 3)
    if ids.size != len(vertices) or np.any((ids < 0) | (ids >= len(points))):
        raise ValueError("Invalid Qhull vertex index.")
    if not np.array_equal(vertices, points[ids]) or np.any((faces < 0) | (faces >= len(ids))):
        raise ValueError("Invalid Qhull vertex correspondence.")
    center = vertices.mean(axis=0)
    cones = np.linalg.inv(vertices[faces] - center)
    return center, cones, np.bitwise_or.reduce(masks[ids][faces], axis=1)


def ray_masks(rays, cones, masks):
    # A ray intersects a facet iff it is a nonnegative combination of its three
    # corner directions. Test all tied facets to retain shared edge support.
    scores = np.einsum("ij,kj->ik", rays, cones.sum(axis=2))
    best = scores.max(axis=1, keepdims=True)
    rows, candidates = np.nonzero(np.isclose(scores, best, atol=1e-12, rtol=1e-9))
    weights = np.einsum("ij,ijk->ik", rays[rows], cones[candidates])
    hits = (weights >= -1e-8 * best[rows]).all(axis=1)
    result = np.zeros((len(rays), masks.shape[1]), dtype="<u8")
    np.bitwise_or.at(result, rows[hits], masks[candidates[hits]])
    if not np.all(best > 0) or not np.all(result.any(axis=1)):
        raise ValueError("Undefined hull correspondence.")
    return result


def projected_masks(points, support):
    center, cones, masks = support
    result = np.empty((len(points), masks.shape[1]), dtype="<u8")
    for start in range(0, len(points), 256):
        rays = points[start:start + 256] - center
        result[start:start + len(rays)] = ray_masks(rays, cones, masks)
    return result


def generated_masks(seed, triangles, support):
    points = np.fromfile(seed / "latest.bin", "<f8").reshape(-1, 3)
    used, inverse = np.unique(triangles, return_inverse=True)
    vertices = projected_masks(points[used], support)
    corners = vertices[inverse.reshape(triangles.shape)]
    centers = projected_masks(points[triangles].mean(axis=1), support)
    return centers | np.bitwise_or.reduce(corners, axis=1)


def provenance(stage, previous, pieces, slots):
    seed = stage / "seed"
    faces = guide_ancestry.faces(seed)
    origin = np.fromfile(seed / "old-faces.bin", "<i4")
    accepted = guide_ancestry.faces(stage / "validated")
    if len(origin) != len(faces) or not np.array_equal(faces, accepted):
        raise ValueError("Incomplete guide face correspondence.")
    support = hull_support(stage / "fixture/radius/child-hull", pieces, slots)
    owners = np.zeros((len(faces), slots[-1] // 64 + 1), dtype="<u8")
    owners[origin < 0] = generated_masks(seed, faces[origin < 0], support)
    guide_ancestry.inherit(previous, seed, faces, origin, owners)
    if not owners.any(axis=1).all():
        raise ValueError("Guide faces without physical support.")
    guide_ancestry.record_vertices(stage, previous, slots[-1])
    np.save(stage / guide_ancestry.FILE, owners, allow_pickle=False)
