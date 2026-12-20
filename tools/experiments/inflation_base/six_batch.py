"""Controlled checkpoint study for the supplied BodyParts3D T-pose project."""
import sys
from dataclasses import replace
from pathlib import Path

import igl
import numpy as np
from anthroforge.application.mesh_fit.model import Surface, frozen
from capture import call, capture, checkpoint, intake, prepared, private, review
from quality import crossings, samples
from study import write_table

from anthroforge.native.mesh import NativeCancellation

FIRST = "689df9b967bb4bb5b412478c0c4969dc"
STAGES = ("Torso and spine", "Head", "Arms and shoulders", "Hands", "Pelvis and legs", "Feet")
TORSO = (13398, 13377, 13336, 13358, 79979, 13375)
DELTOID = (34680, 34682, 34684)
FOREARM = (38479, 38501)
LEGS = (22354, 22548)
CODES = TORSO + DELTOID + (32547, 37697) + FOREARM + LEGS
SAVED = {
    13398: "Serratus anterior", 13377: "Rectus abdominis", 13336: "External oblique",
    13358: "Latissimus dorsi", 32547: "Infraspinatus", 38501: "Extensor digitorum",
    22354: "Sartorius", 22548: "Extensor digitorum longus",
}


def stages(code):
    if code in LEGS:
        return (4, 5)
    if code in FOREARM or code == 37697:
        return (2, 3, 5)
    if code in TORSO:
        return range(6)
    return (1, 2, 5)


def blend(x, low, high):
    w = np.clip((x-low)/(high-low), 0., 1.)
    return w*w*(3.-2.*w)


def arm_weight(code, points):
    # Reproduce the prior 56-group study's shoulder pose for these references only.
    x, _, z = (points*1000).T
    if code in DELTOID:
        return np.maximum(blend(-x, 143, 193), blend(z, 1352, 1280))
    if code == 13358:
        return blend(-x, 104, 174)*blend(z, 1150, 1240)
    if code == 79979:
        return blend(-x, 90, 177)*blend(z, 1150, 1225)
    if code == 32547:
        return blend(-x, 110, 170)
    if code == 37697:
        return np.maximum(blend(-x, 135, 173), blend(z, 1304, 1240))
    return np.ones(len(points)) if code in FOREARM else np.zeros(len(points))


def pose_points(doc, code, points):
    bone = "Right radius" if code in FOREARM else "Right humerus"
    entity = next(e for e in doc.entities if e.name == bone)
    matrix = np.array(entity.matrix).reshape(4, 4)
    shifted = points + np.array(entity.geometry_offset)
    placed = shifted @ matrix[:3, :3].T + matrix[:3, 3]
    return frozen(points + arm_weight(code, points)[:, None]*(placed-points))


def fixed(session, draft, code):
    source = Surface.read(intake.selected(session.engine, draft.source, 0))
    work = draft.rig.surface
    mesh = Surface(pose_points(session.document, code, work.v), work.f)
    nodes = pose_points(session.document, code, draft.rig.nodes)
    rig = replace(draft.rig, surface=mesh, nodes=nodes)
    zero = frozen(np.zeros(3))
    pose = replace(draft.pose, origin=zero, anchor=zero, rotation=frozen(np.eye(3)),
                   scale=1., docked=nodes)
    target = Surface(pose_points(session.document, code, source.v), source.f)
    return replace(draft, rig=rig, pose=pose), target


def inspect(session):
    rows = session.command("guide.inspect")["checkpoints"]
    if tuple(row["label"] for row in rows) != STAGES:
        raise ValueError("Expected the six batch T-pose project")
    for i, row in enumerate(rows):
        if not (row["number"] == i and row["current"] and row["assignable"]):
            raise ValueError("Stale or unavailable checkpoint")
    return rows


def contact(points, guide):
    dist = igl.signed_distance(points, guide.v*1000, guide.f,
                               igl.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
    return dict(inside_mm1=round(100*np.mean(dist < -1.), 2),
                beyond_mm30=round(100*np.mean(dist > 30.), 2),
                distance_p95=round(np.percentile(abs(dist), 95), 3))


def validate_guides(session, stages):
    for row in stages:
        target = checkpoint.target(session, row["id"])
        guide = checkpoint.surface(session.resources, target)
        f = guide.f
        if len(igl.boundary_facets(f)[0]) or crossings(guide.v*1000, f):
            raise ValueError("Open or crossing checkpoint")
        if not igl.is_edge_manifold(f)[0] or not igl.is_vertex_manifold(f).all():
            raise ValueError("Non-manifold guide")


def preview(session, draft, target, item, row, path):
    key = checkpoint.target(session, item["id"])
    candidate = replace(draft, target=key)
    result = review.preview(session.document, session.resources, candidate,
                            NativeCancellation(session.engine))
    row.update(proposed=len(result.result), selected=len(result.selected),
               invalid=sum(bool(r.error) for r in result.result))
    capture(session, result, target, path)
    with np.load(path) as saved:
        if str(saved["checkpoint"]) != item["id"] or not np.array_equal(saved["p"], target.v*1000):
            raise AssertionError("Capture mismatch")
        row.update(regions=igl.facet_components(saved["f"])[0], vertices=len(saved["a"]))


def observe(session, fixed_pose, item, info, points, output):
    draft, target = fixed_pose
    folder = output / ("g" + str(item["number"]))
    folder.mkdir(exist_ok=True)
    row = dict(case=folder.name+"-"+draft.source.name, stage=item["label"], **info)
    key = checkpoint.target(session, item["id"])
    row.update(contact(points, checkpoint.surface(session.resources, key)))
    try:
        preview(session, draft, target, item, row, folder / (draft.source.name+".npz"))
    except ValueError as exc:
        row["error"] = str(exc)
    print(row["case"], row.get("regions", row.get("error")), flush=True)
    return row


def muscle(session, code, items, source, output):
    draft = prepared(session, source/f"FMA{code}.stl")
    try:
        pose = fixed(session, draft, code)
        target = pose[1]
        p, g = target.v*1000, target.f
        points = samples(p, g, 30000, 2077)
        fraction = 100*len(g)/sum(draft.source.counts)
        info = dict(kept_pct=round(fraction, 3), target_crossings=crossings(p, g))
        return [observe(session, pose, items[i], info, points, output) for i in stages(code)]
    finally:
        call(session, "mesh_fit.edit", mesh=draft.id, action="delete")


def controls(session, items, output):
    folder = output/"saved"
    folder.mkdir(exist_ok=False)
    for code, name in SAVED.items():
        obj = next(o for o in session.document.objects if o.name == "Right " + name)
        stage = next(i for i, row in enumerate(items) if row["id"] == obj.support_layer)
        mesh = Surface.read(session.resources.meshes[obj.result.asset].mesh)
        with np.load(output/f"g{stage}"/f"FMA{code}.npz") as sample:
            if str(sample["checkpoint"]) != obj.support_layer:
                raise AssertionError("Saved footprint is attached to a different checkpoint")
            fields = {k: sample[k] for k in ("p", "g", "v", "t", "parts", "checkpoint")}
            np.savez(folder/f"FMA{code}.npz", a=mesh.v*1000, f=mesh.f, **fields)


def run(project, source, output):
    output.mkdir(parents=True, exist_ok=False)
    with private(project, FIRST) as session:
        items = inspect(session)
        validate_guides(session, items)
        rows = []
        for code in CODES:
            rows.extend(muscle(session, code, items, source, output))
            write_table(output / "observations.csv", rows)
        controls(session, items, output)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
