"""Qualify fresh application capture against archived and independently expanded experiments."""

import json
import shutil
import sys
from types import SimpleNamespace

import numpy as np
from compare_capture_policies import BASE, OUT, all_bone_defects, environment, save

RESULTS = BASE / "weighted-integration"
FIELDS = ("point_ids", "targets", "bindings", "weights", "references")


def capture_asset(session):
    from anthroforge.application import guide_attachment_capture, guiding_surface

    doc = session.document
    capture = guiding_surface.capture(session.engine, doc, session.resources, 0)
    request = SimpleNamespace(engine=session.engine, capture=capture, document=doc,
                              cancel=0, minimum_thickness=0.01)
    stage = doc.guiding_surface.layers[0].stage
    mesh, payload = session.assets[stage.asset].mesh, session.resources.skin[stage.data]
    asset = guide_attachment_capture.capture(request, mesh, payload)
    save_fixture(session, stage, asset)
    return asset, capture


def production(session):
    from export_multiple import compact

    from anthroforge.application import skin_avbd_capture

    asset, capture = capture_asset(session)
    arrays, error = compact(asset.arrays, json.loads(asset.metadata),
                            skin_avbd_capture.indexed_surfaces(capture))
    assert error < 1e-10
    return arrays


def save_fixture(session, stage, asset):
    from dataclasses import replace

    from anthroforge.application import storage

    session.resources.skin[asset.digest] = asset
    doc = session.document
    guide = doc.guiding_surface.published({"scp_guide": replace(stage, attachment=asset.digest)})
    storage.atomic_save(RESULTS / "weighted.anthroforge", replace(doc, guiding_surface=guide),
                        session.resources)


def capture_fixture(replay):
    capture = replay.causal.capture
    working = RESULTS / "baseline.anthroforge"
    shutil.copyfile(capture.SOURCE, working)
    session = capture.Session("Weighted guide qualification")
    try:
        session.command("open", path=str(working))
        session.wait(60)
        return production(session)
    finally:
        session.close()


def patch_spacing(replay, primary, target, selected):
    if np.any(replay.BIND["bones"] == target):
        return replay.guide_spacing(target)
    points = primary["point_ids"][selected]
    faces = primary["triangles"]
    local = faces[np.isin(faces, points).any(1)]
    edges = {tuple(sorted(edge)) for a, b, c in local for edge in ((a, b), (b, c), (c, a))}
    lengths = [np.linalg.norm(primary["vertices"][a] - primary["vertices"][b]) for a, b in edges]
    return float(np.median(lengths))


def reference(replay, primary):
    from nearby_frames import additional

    batches = [{key: primary[key] for key in FIELDS}]
    for target, surface in enumerate(replay.SURFACES):
        selected = primary["targets"] == target
        if not selected.any():
            continue
        spacing = patch_spacing(replay, primary, target, selected)
        extra, _ = additional(replay.causal.ENGINE, surface, primary, target, spacing * 0.5)
        if extra is not None:
            batches.append(extra)
    return primary | replay.combined(batches)


def control(arrays):
    ids, owners = arrays["point_ids"], arrays["targets"]
    first = np.r_[True, (np.diff(ids) != 0) | (np.diff(owners) != 0)]
    keep = first | np.isin(owners, [16, 17])
    return arrays | {key: arrays[key][keep] for key in FIELDS}


def compare(actual, expected):
    errors = {}
    for key in expected:
        if key in ("bindings", "weights", "references", "vertices"):
            errors[key] = float(np.max(np.abs(actual[key] - expected[key])))
            np.testing.assert_allclose(actual[key], expected[key], atol=1e-10, rtol=0, err_msg=key)
        else:
            np.testing.assert_array_equal(actual[key], expected[key], err_msg=key)
    return errors


def definitions(replay):
    actual = capture_fixture(replay)
    actual.update(replay.combined([{key: actual[key] for key in FIELDS}]))
    primary = dict(np.load(OUT / "weighted-p2.npz"))
    expanded = reference(replay, primary)
    saved = dict(np.load(OUT / "weighted-p2-nearby.npz"))
    for name, data in (("app", actual), ("independent", expanded), ("control", control(actual))):
        np.savez_compressed(RESULTS / (name + ".npz"), **data)
    errors = dict(expanded=compare(actual, expanded), control=compare(control(actual), saved))
    save("capture.json", dict(errors=errors, frames=len(actual["targets"]),
         primary_frames=len(primary["targets"]), vertices=len(actual["vertices"])), RESULTS)


def case(replay, actual, expected, name, bone, delta, policy):
    folder = BASE / f"scale-sweep/{name}-{delta}"
    tag = f"{policy}-scale{delta}"
    result = replay.measure(dict(bone=bone, folder=folder), actual, tag)
    measured = replay.causal.OUT / f"{bone}-{tag}"
    points = np.fromfile(measured / "latest.bin", "<f8").reshape(-1, 3)
    oracle = replay.evaluate(expected, replay.meshes(folder / "bones.bin"), "cpu")
    error = float(np.max(np.abs(points - oracle)))
    np.testing.assert_allclose(points, oracle, atol=1e-10, rtol=0)
    defects = all_bone_defects(replay, measured)
    depths = [item["max_depth"] for item in defects.values()]
    return dict(case=name, delta=delta, policy=policy, error=error, depth=max(depths, default=0),
                parity=result["parity"], reversal=result["reversal_error"],
                audit=result["audit"]["whole_shell"], defects=defects)


def archived(row, bone, delta):
    tag = f"{bone}-weighted-p2-nearby-scale{delta}"
    original = OUT / "measurements" / tag
    rerun = RESULTS / "measurements" / f"{bone}-control-scale{delta}"
    before, after = (np.fromfile(p / "latest.bin", "<f8") for p in (original, rerun))
    row["archived_error"] = float(np.max(np.abs(before - after)))
    np.testing.assert_allclose(before, after, atol=1e-10, rtol=0)
    audit = json.loads((original / "measurement.json").read_text())["whole_shell"]
    for label in audit:
        for key in ("self", "outside", "crossings", "degenerate"):
            assert row["audit"][label][key] == audit[label][key]
    return row


def qualify(replay):
    names = ("app", "independent", "control")
    app, ref, scoped = (dict(np.load(RESULTS / (n + ".npz"))) for n in names)
    saved = dict(np.load(OUT / "weighted-p2-nearby.npz"))
    report = []
    for name, bone in (("Sternum", 25), ("Little_Toe", 16)):
        for delta in (0, 0.1, 1, 5, 10):
            narrow = case(replay, scoped, saved, name, bone, delta, "control")
            report.append(archived(narrow, bone, delta))
            report.append(case(replay, app, ref, name, bone, delta, "app"))
            save("comparison.json", report, RESULTS)


if __name__ == "__main__":
    replay, _ = environment(RESULTS)
    {"capture": definitions, "sweep": qualify}[sys.argv[1]](replay)
