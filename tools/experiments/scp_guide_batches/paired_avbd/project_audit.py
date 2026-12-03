"""Audit real unpaired SCPs and evaluate the 0.4.5 oblique support tolerance."""

import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from anthroforge.application import (
    guide_contributions,
    guide_layers,
    skin_avbd_capture,
    skin_capture,
)
from anthroforge.core.entities import IDENTITY
from anthroforge.native import point_attachments
from tools.experiments.scp_guide_batches.study import capture_project, indexed_mesh

FLIP = np.array([1.0, -1.0, 1.0])


def load_mesh(engine, directory):
    pts = np.fromfile(directory / "latest.bin", "<f8").reshape(-1, 3)
    indices = np.fromfile(directory / "faces.bin", "<i4")
    return engine.create_mesh(pts, indices, np.arange(0, len(indices) + 1, 3))


def project(surface, points):
    _, rows = point_attachments.capture(surface.engine, [surface.handle], [IDENTITY], points)
    loc = np.einsum("ij,ijk->ik", rows[:, 3:6], surface.array(0)[rows[:, :3].astype(int)])
    return loc, np.linalg.norm(loc - points, axis=1)


def distances(values):
    return dict(
        zip(("median", "p95", "max"), map(float, np.quantile(values, [0.5, 0.95, 1])), strict=True)
    )


def oblique_samples(request, old):
    doc, resources = request.document, request.resources
    source = guide_layers.tissues(doc, doc.guiding_surface.layers[0].id)[0]
    item = doc.object(source.owner)
    capture = skin_capture.surface(request.engine, doc, resources, source)
    base, _ = guide_contributions.material_samples(doc, resources, item, old, capture, 0)
    return item.name, base


def oblique(request, old, current):
    name, base = oblique_samples(request, old)
    original, shift = project(current, base)
    reflected = original * FLIP
    _, errors = project(current, reflected)
    tol = max(np.linalg.norm(np.subtract(current.bounds[3:], current.bounds[:3])) * 1e-7, 1e-12)
    return dict(
        owner=name,
        samples=len(base),
        supported=int(sum(errors <= tol)),
        tolerance=tol,
        original_shift=distances(shift),
        reflected_gap=distances(errors),
        gate=production_gate(current, reflected),
    )


def production_gate(current, reflected):
    try:
        guide_contributions.physical_faces(current, reflected, [], "root-mirror", 0)
    except ValueError as error:
        return str(error)
    return "accepted"


def audit_source(exe, stage, directory, geometry):
    directory.mkdir(parents=True, exist_ok=True)
    obstacle = directory / "input.bin"
    skin_avbd_capture.write_meshes(obstacle, [geometry])
    (directory / "bone-groups.txt").write_text(f"{stage}\n{obstacle}\n")
    subprocess.run([exe, "bone-groups", directory], check=True, capture_output=True)
    return json.loads((directory / "bones/validation.json").read_text())


def region_support(surface, mask):
    tri = surface.array(3)[mask]
    if not len(tri):
        return {}
    _, gaps = project(surface, surface.array(0)[tri].mean(axis=1) * FLIP)
    return dict(reflected_face_centers=distances(gaps))


def source_rows(request, stage, owners, keys, exe, surface):
    table = skin_avbd_capture.indexed_surfaces(request.capture)
    result = {}
    flags = np.load(stage / "guide-contributors.npy")
    for i, key in enumerate(keys):
        if key not in owners:
            continue
        name = request.document.object(key).name
        mask = (flags[:, i // 64] & (np.uint64(1) << np.uint64(i % 64))) != 0
        data = audit_source(
            exe, stage, stage.parent / "individual" / str(i), indexed_mesh(table[key])
        )
        result[name] = dict(faces=int(sum(mask)), **data, **region_support(surface, mask))
    return result


def evaluate(package, dist, out):
    runtime, req = capture_project(SimpleNamespace(project=package, dist=dist))
    old = req.resources.meshes[req.document.guiding_surface.layers[0].stage.asset].mesh
    stage = out / "accepted"
    current = load_mesh(req.engine, stage)
    rows = json.loads((out / "sources.json").read_text())
    keys = [r["owner"] for r in rows]
    unpaired = set(keys) - {r["owner"] for r in rows if r["instance"]}
    exe = runtime / "build/avbd-envelope/cuda-native/af_vcp_clearance_geometry.exe"
    sources = source_rows(req, stage, unpaired, keys, exe, current)
    drift = distances(np.r_[project(old, current.array(0))[1], project(current, old.array(0))[1]])
    result = dict(oblique=oblique(req, old, current), unpaired=sources, drift=drift)
    (out / "project-audit.json").write_text(json.dumps(result, indent=2))


if __name__ == "__main__":
    evaluate(*map(Path, sys.argv[1:]))
