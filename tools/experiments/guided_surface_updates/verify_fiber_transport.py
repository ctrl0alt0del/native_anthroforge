"""Replay authored guide Fibers and VCPs on the 58-bone inventory through public commands."""

import argparse
import json
from collections import defaultdict
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

import numpy as np

from anthroforge.application import (
    fiber_trace,
    geodesic_evaluation,
    guide_landmarks,
    surface_providers,
)
from anthroforge.application.session import Session
from anthroforge.core.fibers import Fiber
from anthroforge.core.surface_references import SurfaceReference
from anthroforge.native import attachment_executor

BONES = ("Sternum", "Little_Toe")
POSES = (1.0, 1.01, 1.10, 1.01, 1.0)


def ready(session):
    session.wait(900)
    errors = [j.error for j in session.scheduler.jobs if j.error]
    layers = session.command("guide.inspect")["layers"]
    if errors or not all(row["current"] for row in layers):
        raise RuntimeError((errors, layers))


def bone(session, name):
    return next(item for item in session.document.entities if item.name == name)


def controls(session, name):
    reference = SurfaceReference(bone(session, name).id, "SCP_GEOMETRY")
    src = surface_providers.get(session.engine, session.document, session.assets, reference)
    frame = np.asarray(src.frame).reshape(4, 4)
    vertices = src.resource.mesh.array(0) @ frame[:3, :3].T + frame[:3, 3]
    _, guide = guide_landmarks.mesh(session.document, session.resources, "root")
    centers = guide.array(0)[guide.array(3)].mean(axis=1)
    nearest = np.argsort(np.linalg.norm(centers - vertices.mean(axis=0), axis=1))
    return [dict(position=p.tolist(), radius=.001) for p in centers[nearest[[0, 8, 20, 33]]]]


def muscle(session, name):
    pts = controls(session, name)
    curve = session.command("curve.create", engine="GEODESIC", layer="root", points=pts[:3], name=name + " Curve")
    ready(session)
    fiber = session.command("fiber.create", curve=curve, name=name + " Fiber")
    joint = session.document.object(fiber).points[1]
    branch = session.command("curve.branch.create", source=dict(curve=fiber, point=joint.id), points=[pts[1], pts[3]])
    ready(session)
    vcp = session.command("tissue.create", source=fiber, name=name + " VCP")
    ready(session)
    return fiber, branch, vcp


def fiber_geometry(session, key, stage):
    item = session.document.object(key)
    asset = session.resources.paths[item.result.asset]
    assert item.result.status == "ready" and asset.guide_asset == stage.asset
    records = asset.capture.records
    vertices = session.assets[stage.asset].mesh.array(0)
    expected = np.einsum("ij,ijk->ik", records[:, 3:6], vertices[records[:, :3].astype(int)])
    np.testing.assert_allclose(asset.material, expected, atol=1e-10, rtol=0)
    return asset.path.array().copy()


def snapshot(session, muscles):
    stage = session.document.guiding_surface.layers[0].stage
    state = {}
    for fiber, branch, vcp in muscles:
        final = session.document.object(vcp).final_result
        assert final.status == "ready" and final.asset
        state[vcp] = session.assets[final.asset].mesh.array(0).copy()
        for key in (fiber, branch):
            state[key] = fiber_geometry(session, key, stage)
    return state


def observe(stats, module, name):
    original = getattr(module, name)
    def timed(*args, **kwargs):
        label = name
        if module is geodesic_evaluation:
            label = "fiber_geodesic" if isinstance(args[3], Fiber) else "ordinary_geodesic"
        start = perf_counter()
        try:
            return original(*args, **kwargs)
        finally:
            stats[label][0] += 1
            stats[label][1] += perf_counter() - start
    return patch.object(module, name, timed)


def compare(state, previous):
    for key in state:
        np.testing.assert_array_equal(state[key], previous[key])


def reopen(session, saved):
    session.command("save", path=str(saved), blocked_policy="wait")
    session.command("open", path=str(saved))
    ready(session)


def sequence(session, muscles, name, stats, saved):
    ref = dict(target=bone(session, name).id, path=["transform", "scale"], component=0)
    baseline = session.command("property.get", reference=ref)["value"]
    seen = {}
    for factor in POSES:
        start, state = edit(session, muscles, ref, baseline * factor, stats)
        if factor in seen:
            compare(state, seen[factor])
        seen[factor] = state
        report(name, factor, start, stats)
        if factor == 1.10:
            reopen(session, saved)
            compare(snapshot(session, muscles), state)


def edit(session, muscles, ref, value, stats):
    stats.clear()
    start = perf_counter()
    session.command("property.set", reference=ref, value=value)
    ready(session)
    return start, snapshot(session, muscles)


def report(name, factor, start, stats):
    print(json.dumps(dict(bone=name, scale=factor, elapsed=perf_counter()-start, timing=stats)), flush=True)
    assert "fiber_geodesic" not in stats and "capture" not in stats


def run(session, inventory, saved):
    session.command("open", path=str(inventory))
    ready(session)
    if not session.document.guiding_surface.layers[0].stage.attachment:
        session.command("guide.layer.build", layer="root")
        ready(session)
    muscles = [muscle(session, name) for name in BONES]
    stats = defaultdict(lambda: [0, 0.0])
    with ExitStack() as stack:
        for module, name in ((fiber_trace, "capture"), (fiber_trace, "publish"),
                             (geodesic_evaluation, "evaluate"), (attachment_executor, "outputs")):
            stack.enter_context(observe(stats, module, name))
        for name in BONES:
            sequence(session, muscles, name, stats, saved)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        session = Session("Guide Fiber replay")
        try:
            run(session, args.inventory.resolve(), Path(folder) / "reopen.anthroforge")
        finally:
            session.close()


if __name__ == "__main__":
    main()
