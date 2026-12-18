"""Deformation reference lifecycle, source ownership and reload without recomputation."""

import json
from dataclasses import asdict, replace

import numpy as np
import pytest

from anthroforge.application import skin_assets, skin_reference_evaluation, storage
from anthroforge.application.assets import Asset
from anthroforge.core.skin import SkinStage
from anthroforge.core.skin_sources import contributors
from tests.conftest import CUBE
from tests.graph_fixtures import add_graph

QUADS = "quad-topology"


def topology(session):
    """A graph bone with a quad cube as its skin topology: bone fitting requires quads, and a
    graph SCP's skinned mesh is triangles. The engine reads the cube as plain geometry."""
    key = add_graph(session, "box")
    quad_topology(session)
    return key


def quad_topology(session):
    mesh = session.engine.import_mesh(CUBE, 1, False)
    session.assets[QUADS] = Asset(mesh, "generated", "", 1.0, False)
    data = skin_assets.create({}, dict(sources=[asdict(r) for r in contributors(session.document)]))
    session.resources.skin[data.digest] = data
    skin = session.document.skin
    settings = replace(skin.deformation_settings, proxy_resolution=8)
    stage = SkinStage(asset=QUADS, data=data.digest)
    session.replace_document(skin=replace(skin, topology=stage, deformation_settings=settings))


def build(session):
    key = session.command("skin.reference.build")
    session.wait()
    job = session.scheduler.registry.by_id[key]
    assert job.state == "succeeded", job.error
    return session.document.skin


def test_real_proxy_reference_identity_and_persistence(session, tmp_path):
    topology(session)
    skin = build(session)
    reference = session.resources.skin[skin.reference]
    assert json.loads(reference.metadata)["tissue_surface"] == "FINISHED"
    before = session.assets[skin.topology.asset].mesh.array(0)
    assert reference.arrays["embedding_ids"].shape == (len(before), 4)
    np.testing.assert_array_equal(session.assets[skin.final.asset].mesh.array(0), before)
    path = tmp_path / "reference.anthroforge"
    storage.atomic_save(path, session.document, session.resources)
    document, resources = storage.read_package(path, session.engine)
    assert document.skin == skin and resources.skin[skin.reference].digest == skin.reference
    assert set(skin.reference_sources) <= resources.meshes.keys()


def test_reference_undo_redo_and_preference_retention(session):
    topology(session)
    before = session.document.skin
    skin = build(session)
    session.command("preferences.set", skin_tissue_surface="INFLATED_REST")
    assert session.document.skin == skin
    session.command("undo")
    assert session.document.skin == before
    session.command("redo")
    session.wait()
    assert session.document.skin == skin


def fail_proxy(*args):
    raise ValueError("fixture proxy failure")


def test_reference_replacement_failure_keeps_accepted_output(session, monkeypatch):
    topology(session)
    skin = build(session)
    monkeypatch.setattr(skin_reference_evaluation, "proxy", fail_proxy)
    key = session.command("skin.reference.build")
    session.wait()
    assert session.scheduler.registry.by_id[key].state == "failed"
    assert session.document.skin == skin
    assert skin.reference in session.resources.skin


def test_missing_topology_blocks_reference_preparation(session):
    with pytest.raises(ValueError, match="topology"):
        session.command("skin.reference.build")
    assert not session.document.skin.reference
