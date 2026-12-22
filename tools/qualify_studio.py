"""Exercise the approved local six-checkpoint references in isolated sessions."""

import argparse
import os
from contextlib import contextmanager
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import studio_latissimus

from anthroforge.application import projects, storage, tissue_tasks
from anthroforge.application import skin_builder_configuration as configuration
from anthroforge.application.mesh_fit import checkpoint, controls, intake
from anthroforge.application.mesh_fit.model import Draft, Pose, Surface, frozen
from anthroforge.application.session import Session
from anthroforge.application.studio import audit, transaction
from anthroforge.native.mesh import NativeCancellation

PROJECT = "BodyParts3D-T-pose-56-Muscle-Groups-0.6.2.anthroforgex"
DIGEST = "59B111ABF8E1EF11443D312487C61C2141EF1121E85B774C8D3CFB416D91CCD2"
CASES = {"rectus": (13377, 0, 1), "serratus": (13398, 0, 1), "latissimus": (13358, 1, 2)}


@contextmanager
def fixture(root):
    path = root / "skeleton-v3" / PROJECT
    if sha256(path.read_bytes()).hexdigest().upper() != DIGEST:
        raise ValueError("Unexpected study revision.")
    with TemporaryDirectory() as tmp:
        os.environ["ANTHROFORGE_PREFERENCES_PATH"] = str(Path(tmp)/"preferences.json")
        session = Session("Qualification")
        try:
            adopt(session, path)
            yield session
        finally:
            session.close()


def adopt(session, path):
    projects.adopt(session, *storage.read_package(path, session.engine))
    projects.synchronize_loaded(session)
    doc = session.document
    projected = configuration.projected(doc, configuration.automatic(doc.guiding_surface))
    if projected is not doc:
        projects.adopt(session, projected, session.resources.snapshot())
    session.command("update_mode", mode="MANUAL")


def smooth(t):
    s = np.clip(t, 0., 1.)
    return s*s*(3-2*s)


def study_pose(doc, xyz):
    arm = next(e for e in doc.entities if e.name == "Right humerus")
    matrix = np.array(arm.matrix).reshape(4, 4)
    placed = (xyz + np.asarray(arm.geometry_offset)) @ matrix[:3, :3].T + matrix[:3, 3]
    x, _, z = (xyz*1000).T
    weight = smooth((-x-104)/70)*smooth((z-1150)/90)
    return frozen(xyz + weight[:, None]*(placed-xyz))


def component(session, path, index, code, cancel):
    engine = session.engine
    raw = intake.intake(engine, path, .001, False)
    source = intake.separate(engine, raw, range(len(raw.counts)))
    if sum(source.counts) != len(raw.full.f):
        raise ValueError("Source faces lost during preparation.")
    original = Surface.read(intake.selected(engine, source, index))
    rig = controls.build(engine, source, (index,), True, cancel.handle)
    if code == 13358:
        def pose(p):
            return study_pose(session.document, p)
        rig = replace(rig, nodes=pose(rig.nodes), surface=replace(rig.surface, v=pose(rig.surface.v)))
        source = replace(source, full=replace(source.full, v=pose(source.full.v)))
    return source, original, rig


def prepare(session, root, case, cancel):
    code, index, stage = CASES[case]
    layers = session.document.guiding_surface.layers
    key = [r.id for r in layers if r.enclosure][stage]
    session.command("guide.checkpoint.select", checkpoint=key)
    path = root / "surface-muscles" / "stl" / f"FMA{code}.stl"
    source, original, rig = component(session, path, index, code, cancel)
    pose = Pose(np.zeros(3), np.zeros(3), np.zeros(3), np.eye(3), docked=rig.nodes)
    draft = Draft(case, case, checkpoint.target(session, key), source, (index,), rig, pose)
    print(case, key, source.counts, len(rig.nodes), "MCS controls")
    return draft, original


def slips():
    spans = [(291,314,354,371), (202,222,384,398), (114,135,401,414), (59,76,420,427),
             (724,8,429,436), (677,690,438,445), (638,651,447,455), (581,595,457,465),
             (531,542,467,475)]
    pairs = [dict(id=str(i+1), origin=[a,b], insertion=[c,d], group=1+(i>=2)+(i>=4))
             for i, (a,b,c,d) in enumerate(spans)]
    dividers = [[255,378],[175,400],[100,416],[46,428],[705,437],[672,446],[610,456],[555,466]]
    return dict(pairs=pairs, mode="Grouped", dividers=dividers, enabled=True)


def options(case):
    preset = ["IMPLICIT_LOBES", 18] if case == "rectus" else ["EDGE_BAND", 3]
    extra = studio_latissimus.options() if case == "latissimus" else {}
    if case == "serratus":
        extra["saved"] = "f03790bc-ae80-45c7-910a-b539118e9add"
        extra["directions"] = slips()
    detail = 0 if case == "latissimus" else .75
    return dict(preset=preset, construction=dict(detail=detail), **extra)


def accept(session, draft, corrections=None):
    session.begin()
    session.mesh_fit.replace(None, draft)
    session.commit()
    opts = options(draft.name) if corrections is None else corrections(session, draft)
    job = session.command("studio.run", mesh=draft.id, options=opts)
    session.wait()
    status = session.command("studio.status")
    print({k:v for k,v in status.items() if k not in ("presets", "warnings", "reduction")})
    if not status["valid"]:
        raise ValueError((session.scheduler.errors, status["error"]))
    key = session.command("studio.create", token=job)
    assert not session.mesh_fit.drafts
    return key


def history(session, key, draft, before):
    approved = session.document.object(key)
    session.command("undo")
    assert session.document.guiding_surface == before.guiding_surface
    assert session.mesh_fit.get(draft.id) is draft
    assert key not in session.document.registry.records
    session.command("redo")
    assert not session.mesh_fit.drafts
    assert session.document.object(key).placement == approved.placement
    print("create, undo and redo passed")


def update(session, key, changes):
    session.command("tissue.morphology", target=key, changes=changes)
    for phase in ("rest", "intrinsic", "final"):
        tissue_tasks.request(session, key, phase)
        session.wait()
        result = getattr(session.document.object(key), phase+"_result")
        assert result.status == "ready", (result.status, result.error, session.scheduler.errors)
    return session.assets[session.document.object(key).rest_result.asset].mesh.array(0)


def recheck(session, key):
    cancel = NativeCancellation(session.engine)
    stage = transaction.Candidate(session.engine, session.document, session.resources)
    source = stage.document.object(stage.document.object(key).source)
    assert not audit.penetrations(stage, key, cancel)
    audit.publish_guide(stage, source.support_layer, cancel)
    print("neutral revalidation passed")


def verify(session, key, expected, rest):
    current = session.document.object(key)
    assert current.placement == expected.placement and current.neutral == expected.neutral
    assert not session.mesh_fit.drafts and not session.studio.recipes
    print("reopened", current.result.status)
    if current.name == "rectus":
        band = dict(center=.5, width=.03, strength=-.25)
        assert np.max(abs(rest-update(session, key, dict(definition=.4, bands=[band])))) > 1e-6
    for value in [0.85, 1.]:
        points = update(session, key, dict(gain=value, definition=0, bands=[]))
        print("gain", value, "max change mm", np.max(abs(rest-points))*1000)
        assert (np.max(abs(rest-points)) < 1e-10) == (value == 1.)
    recheck(session, key)


def qualify(root, case, path):
    with fixture(root) as session:
        draft, _ = prepare(session, root, case, NativeCancellation(session.engine))
        before = session.document
        key = accept(session, draft)
        history(session, key, draft, before)
        item = session.document.object(key)
        points = session.assets[item.rest_result.asset].mesh.array(0).copy()
        session.command("save", path=str(path), blocked_policy="wait")
        print("saved", path.stat().st_size)
        return key, item, points


def run(root, case):
    with TemporaryDirectory() as tmp:
        path = Path(tmp)/"study.anthroforgex"
        key, item, rest = qualify(root, case, path)
        os.environ["ANTHROFORGE_PREFERENCES_PATH"] = str(Path(tmp)/"preferences.json")
        session = Session("Verification")
        try:
            adopt(session, path)
            verify(session, key, item, rest)
        finally:
            session.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("case", choices=CASES)
    args = parser.parse_args()
    run(args.root, args.case)
