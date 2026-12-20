"""Capture a production mesh-fit preview in a private session. All outputs use mm."""
import os
import sys
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from anthroforge.application.mesh_fit import checkpoint, intake, placement, review

from anthroforge.application import projects, storage
from anthroforge.application import skin_builder_configuration as configuration
from anthroforge.application.session import Session
from anthroforge.native.mesh import NativeCancellation


def call(session, key, **params):
    result = session.command(key, **params)
    session.wait(timeout=180)
    status = session.command("mesh_fit.status")
    if status["error"]:
        raise ValueError(status["error"])
    return result


def prepared(session, path):
    call(session, "mesh_import.open", path=str(path))
    draft = session.mesh_fit.drafts[-1]
    if not draft.rig:
        call(session, "mesh_import.prepare", mesh=draft.id, parts=(0,), repair=True)
    if not session.mesh_fit.get(draft.id).rig:
        call(session, "mesh_import.prepare", mesh=draft.id, parts=(0,), repair=False)
    return session.mesh_fit.get(draft.id)


def preview(session, path, original):
    draft = prepared(session, path)
    if original:
        placed = replace(draft.pose, origin=draft.pose.anchor, docked=draft.rig.nodes)
        result = review.preview(session.document, session.resources, replace(draft, pose=placed),
                                NativeCancellation(session.engine))
        return result, review.Surface.read(intake.selected(session.engine, draft.source, 0))
    call(session, "mesh_fit.edit", mesh=draft.id, action="dock")
    call(session, "mesh_footprint.preview", mesh=draft.id)
    ready = session.mesh_fit.get(draft.id)
    return ready, placement.fitted(ready.rig, ready.pose)


def capture(session, draft, target, path):
    candidates = review.approved(session, draft)
    sheets = [review.Surface.read(item.mesh) for item in candidates]
    offsets = np.cumsum([0] + [len(s.v) for s in sheets[:-1]])
    vertices = np.vstack([s.v for s in sheets])
    faces = np.vstack([s.f + i for s, i in zip(sheets, offsets, strict=True)])
    guide = checkpoint.surface(session.resources, draft.target)
    np.savez(path, a=vertices*1000, f=faces, p=target.v*1000,
             g=target.f, v=guide.v*1000, t=guide.f,
             parts=draft.source.counts, checkpoint=draft.target.checkpoint)
    counts = [len(s.v) for s in sheets]
    print(path.stem, counts, len(target.f), len(draft.result), flush=True)


def case(session, path, folder, original):
    try:
        draft, target = preview(session, path, original)
        capture(session, draft, target, folder / (path.stem + ".npz"))
    except ValueError as exc:
        print(path.stem, exc, flush=True)
    finally:
        for draft in session.mesh_fit.drafts:
            call(session, "mesh_fit.edit", mesh=draft.id, action="delete")


@contextmanager
def private(project, identity):
    with TemporaryDirectory() as tmp:
        os.environ["ANTHROFORGE_PREFERENCES_PATH"] = str(Path(tmp) / "preferences.json")
        session = Session("Inflation study")
        try:
            restore(session, project, identity)
            yield session
        finally:
            session.close()


def restore(session, project, identity):
    projects.adopt(session, *storage.read_package(Path(project), session.engine))
    projects.synchronize_loaded(session)
    doc = session.document
    projected = configuration.projected(doc, configuration.automatic(doc.guiding_surface))
    if projected is not doc:
        projects.adopt(session, projected, session.resources.snapshot())
    steps = session.command("guide.inspect")["checkpoints"]
    row = next((r for r in steps if r["id"] == identity), None)
    if not row or not row["current"] or not row["assignable"]:
        raise ValueError("Select a current checkpoint")
    session.command("update_mode", mode="MANUAL")
    session.command("guide.checkpoint.select", checkpoint=identity)


def main(project, identity, destination, mode, *paths):
    if mode not in ('original', 'dock'):
        raise ValueError('Choose original or dock')
    folder = Path(destination)
    folder.mkdir(parents=True, exist_ok=True)
    with private(project, identity) as session:
        for path in paths:
            case(session, Path(path), folder, mode == "original")


if __name__ == "__main__":
    main(*sys.argv[1:])
