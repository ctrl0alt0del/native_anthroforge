"""Graph SCPs in the document (specification_051): an .afgraph file or the editor's current bone
becomes a GRAPH SCP whose mesh is the baked deformed surface, at the source file's coordinates;
the embedded document survives save and reopen; only graph SCP projects need the new version;
a graph SCP's source is replaced only by another graph SCP file."""

import json
import zipfile
from dataclasses import replace
from hashlib import sha256

import numpy as np
import pytest

from anthroforge.application import graph_assets, storage
from anthroforge.application import graph_scp_file as codec
from anthroforge.native.bone_skin import rest_controls
from anthroforge.native.mesh import NativeCancellation
from anthroforge.native.scene import entity_frame
from tests.conftest import CUBE
from tests.graph_fixtures import graph_path
from tests.test_graph_scp_file import document, engine  # noqa: F401 (fixtures)


@pytest.fixture(scope="module")
def afgraph(document, tmp_path_factory):  # noqa: F811
    path = tmp_path_factory.mktemp("bones") / "right bone.afgraph"
    codec.save(path, document)
    return path


def test_baking_gives_the_shaped_surface_and_embeds_the_document(engine, document):  # noqa: F811
    data = codec.encode(document)
    asset = graph_assets.graph_asset(engine, data, "bone.afgraph", NativeCancellation(engine))
    vertices, triangles = graph_assets.surface(engine, document)
    np.testing.assert_array_equal(asset.mesh.array(0), vertices)
    np.testing.assert_array_equal(asset.mesh.array(3), triangles)
    assert asset.graph == data and asset.digest == sha256(data).hexdigest()
    controls = rest_controls(len(document.shape.controls))
    rest = replace(document, shape=replace(document.shape, controls=controls))
    assert not np.allclose(graph_assets.surface(engine, rest)[0], vertices)


def test_a_bone_without_shape_bakes_its_rest_surface_and_one_without_graph_is_refused(
    engine,  # noqa: F811
    document,  # noqa: F811
):
    vertices, triangles = graph_assets.surface(engine, replace(document, shape=None))
    assert len(vertices) > 3 and triangles.max() < len(vertices)
    with pytest.raises(ValueError, match="no graph yet"):
        graph_assets.surface(engine, replace(document, graph=None, shape=None))


def test_import_creates_a_graph_scp_at_the_source_position(session, afgraph, document):  # noqa: F811
    target = session.command("import", path=str(afgraph))["entity_id"]
    session.wait()
    item = session.document.entity(target)
    assert item.primitive.kind == "GRAPH" and item.name == graph_assets.recorded_name(afgraph)
    asset = session.assets[item.primitive.source]
    assert asset.graph == afgraph.read_bytes()
    baked = graph_assets.surface(session.engine, document)[0]
    np.testing.assert_array_equal(session.assets[item.result.asset].mesh.array(0), baked)


def test_add_to_document_takes_the_root_as_parent_and_reopens_identically(
    session, afgraph, tmp_path
):
    root, data = _root(session), afgraph.read_bytes()
    added = session.command("graph.add", data=data, name="L3")["entity_id"]
    session.wait()
    item = session.document.entity(added)
    assert item.parent == root and item.primitive.kind == "GRAPH" and item.name == "L3"
    path = tmp_path / "bones.anthroforge"
    session.command("save", path=str(path), blocked_policy="wait")
    assert _version(path) == storage.VERSION
    session.command("open", path=str(path))
    reopened = session.assets[session.document.entity(added).primitive.source]
    assert reopened.graph == data and reopened.digest == sha256(data).hexdigest()


@pytest.mark.parametrize("route", ["graph.add", "import"])
def test_import_keeps_world_geometry_and_rotates_about_the_bone(session, route):
    path = graph_path("branched")
    source = graph_assets.surface(session.engine, codec.load(path))[0]
    center = (source.max(axis=0) + source.min(axis=0)) / 2
    args = dict(path=str(path)) if route == "import" else dict(data=path.read_bytes(), name="Bone")
    target = session.command(route, **args)["entity_id"]
    session.wait()
    item = session.document.entity(target)
    np.testing.assert_allclose(np.reshape(item.matrix, (4, 4))[:3, 3], center)
    np.testing.assert_allclose(entity_frame(session.engine, item), np.eye(4).ravel(), atol=1e-12)
    session.command("scp.transform", entity=target, values=[*center, 0, 0, 90, 2, 2, 2])
    session.wait()
    frame = entity_frame(session.engine, session.document.entity(target))
    np.testing.assert_allclose(session.engine.world_point(frame, center), center, atol=1e-12)


def test_every_project_is_written_with_the_one_current_version(session, tmp_path):
    session.command("scp.empty", name="Root")
    path = tmp_path / "groups.anthroforge"
    session.command("save", path=str(path), blocked_policy="wait")
    assert _version(path) == storage.VERSION == 16 and storage.READ_VERSIONS == (16,)


def test_a_graph_scp_source_is_replaced_only_by_a_graph_scp_file(session, afgraph):
    root = _root(session)
    target = session.command("import", path=str(afgraph), parent=root)["entity_id"]
    session.wait()
    with pytest.raises(ValueError, match="Only graph SCP files"):
        session.command("scp.mesh.replace.assess", target=target, path=str(CUBE))
    with pytest.raises(ValueError, match="graph SCP"):
        session.command("scp.mesh.replace.assess", target=root, path=str(afgraph))
    _replace(session, target, afgraph)
    after = session.document.entity(target)
    assert after.primitive.kind == "GRAPH" and after.result.status == "ready", after.result.error


def test_a_graph_scp_is_mirrored_like_any_scp(session, afgraph):
    root = session.command("scp.empty", name="Pelvis")
    target = session.command("import", path=str(afgraph), parent=root)["entity_id"]
    session.wait()
    session.command("mirror.configure", target=root, enabled=True)
    session.wait()
    assert f"mirror/{root}/{target}" in session.document.mirrors.instances
    assert session.document.entity(target).result.status == "ready"


@pytest.mark.parametrize(
    "record", [dict(primitive=dict(kind="IMPORTED", source="a")), dict(asset="a", primitive=None)]
)
def test_a_saved_imported_scp_is_refused(record):
    """Imported mesh SCPs went in 0.5.2 (stage D part 3); opening names their replacement."""
    from anthroforge.application.construction_codec import entity_construction

    with pytest.raises(ValueError, match="New SCP from mesh"):
        entity_construction(dict(name="Bone", **record))


def _replace(session, target, path):
    """Assess, expect the same topology with nothing to review, and apply."""
    result = session.command("scp.mesh.replace.assess", target=target, path=str(path))
    session.wait(10)
    state = session.command("scp.mesh.replace.status")
    assert state["state"] == "ready" and state["matching_topology"], state
    session.command("scp.mesh.replace.apply", token=result["token"])
    session.wait(10)


def _root(session):
    return session.command("scp.empty", name="Root")


def _version(path):
    with zipfile.ZipFile(path) as archive:
        return json.loads(archive.read("manifest.json"))["version"]
