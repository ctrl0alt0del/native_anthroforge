"""Accepted instances, detached work, reviewed repair, persistence and history."""
from dataclasses import replace
from pathlib import Path
from threading import Event

import numpy as np
import pytest

from anthroforge.application import guide_material_transfer, guide_retirement, storage
from anthroforge.application.recovery import RecoveryStore
from anthroforge.core.guide_support import support
from tests.graph_fixtures import add_graph
from tests.test_guide_layer_lifecycle import point_tissue
from tests.test_skin_jobs import mock_builder


@pytest.fixture
def guide(session, monkeypatch):
    mock_builder(monkeypatch)
    add_graph(session, "box")
    return session.document.guiding_surface


def detach(session, guide):
    root = guide.layers[0]
    fresh = replace(root, id="replacement", first=True, kind="BATCH", action="batch")
    return guide_retirement.change(session.document, session.resources, (fresh,))


def test_first_build_and_loss_are_distinct(session, guide):
    first = detach(session, guide)
    assert first.active == first.layers[-1].id
    session.replace_document(guiding_surface=first)
    next_step = replace(first.layers[0], id="newinstance")
    changed = guide_retirement.change(session.document, session.resources, (next_step,))
    assert not changed.active
    session.replace_document(guiding_surface=changed)
    with pytest.raises(ValueError, match="checkpoint"):
        session.command("construction.point.create", guided=True)
    with pytest.raises(ValueError, match="guide.checkpoint.select"):
        session.command("guide.layer.select", layer="root")


def test_assignment_recovery_and_save(session, guide, tmp_path):
    point_tissue(session, "first", guide.active, -.3)
    path = tmp_path / "original.anthroforge"
    path.write_bytes(b"intact")
    with pytest.raises(ValueError, match="anthroforgex"):
        storage.atomic_save(path, session.document, session.resources)
    assert path.read_bytes() == b"intact"
    store = RecoveryStore(tmp_path / "recovery")
    result = store.write(session.document, session.resources, str(path), Event(), 2)
    backup = Path(result["path"])
    assert backup.suffix == ".anthroforgex"
    assert len(store.scan()[0]) == 1
    doc, _ = storage.read_package(backup, session.engine)
    assert doc.guiding_surface == session.document.guiding_surface


def test_detached_only_ordinary_save_retains_projection(session, guide, tmp_path):
    session.command("construction.point.create", guided=True, position=[.3, .1, 2])
    with pytest.raises(ValueError, match="anthroforgex"):
        storage.atomic_save(tmp_path / "live.anthroforge", session.document, session.resources)
    updated = detach(session, guide)
    session.replace_document(guiding_surface=updated)
    path = tmp_path / "detached.anthroforge"
    storage.atomic_save(path, session.document, session.resources)
    loaded, _ = storage.read_package(path, session.engine)
    assert loaded.guiding_surface.orphans == updated.orphans
    assert not loaded.guiding_surface.layers[0].stage.asset


def independent(session, guide):
    low = point_tissue(session, "lower", guide.active, -.3)
    support_id = session.document.guiding_surface.layers[-1].id
    first = point_tissue(session, "first", support_id, .22)
    second = point_tissue(session, "second", support_id, .38)
    session.command("object.delete", target=low)
    session.wait()
    return first, second


def test_cancel_and_independent_repair(session, guide):
    targets = independent(session, guide)
    before = session.document
    options = dict(checkpoint=guide.active, targets=targets)
    reviewed = session.command("guide.orphan.preview", **options)
    assert len(reviewed["groups"]) == 2
    session.command("guide.orphan.cancel")
    assert session.document is before
    verify_subset(session, before, options, targets)


def verify_subset(session, before, options, targets):
    reviewed = session.command("guide.orphan.preview", **options)
    group = next(g for g in reviewed["groups"] if targets[0] in g["objects"])
    assert len(group["objects"]) == 3 and not group["error"]
    session.command("guide.orphan.commit", token=reviewed["token"], approved=[group["id"]])
    session.wait()
    doc = session.document
    assert support(doc, doc.object(targets[0])) == options["checkpoint"]
    assert guide_retirement.orphaned_vcp(doc) and len(doc.guiding_surface.layers) == 2
    session.command("undo")
    session.wait()
    assert session.document.guiding_surface == before.guiding_surface


def test_group_cannot_commit_partial_or_stale_preview(session, guide):
    targets = independent(session, guide)
    anchor = session.document.object(targets[0]).source
    options = dict(checkpoint=guide.active, targets=targets)
    review = session.command("guide.orphan.preview", corrections={anchor: []}, **options)
    invalid, = [g for g in review["groups"] if g["error"]]
    with pytest.raises(ValueError, match="complete"):
        session.command("guide.orphan.commit", token=review["token"], approved=[invalid["id"]])
    review = session.command("guide.orphan.preview", **options)
    session.command("construction.point.create", position=[0., 0., 0.])
    with pytest.raises(ValueError, match="changed"):
        session.command("guide.orphan.commit", token=review["token"], approved=[invalid["id"]])


def test_duplicate_seeds_cannot_establish_correspondence():
    seeds = np.arange(16, dtype=np.uint64).reshape(4, 4)
    target = seeds[[2, 0, 0, 3]]
    found = guide_material_transfer.mapping(seeds, target)
    np.testing.assert_array_equal(found, [-1, -1, 0, 3])
