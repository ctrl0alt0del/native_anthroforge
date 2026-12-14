"""Graph SCP files (specification §8): save, open and save again gives an identical file; an
opened file restores the same graph and shape without rebuilding; damaged or newer files are
refused and saving never leaves a partial file."""

import io
import json
import zipfile
from dataclasses import replace

import numpy as np
import pytest

from anthroforge.application import graph_control_keys as control_keys
from anthroforge.application import graph_mirroring as mirroring
from anthroforge.application import graph_preparation as prep
from anthroforge.application import graph_scp as scp
from anthroforge.application import graph_scp_file as codec
from anthroforge.application import graph_shape
from anthroforge.native import bone_graph, bone_skin, skeleton
from anthroforge.native.mesh import GeometryEngine
from tests.test_graph_mirroring import PLANE, SOURCE, _bone
from tests.test_graph_preparation import _stl

CHANGED = (0.1, 0.0, 0.05, 0.0, 0.2, 0.0, 1.1, 1.2, 0.9)


@pytest.fixture(scope="module")
def engine():
    return GeometryEngine()


@pytest.fixture(scope="module")
def document(engine, tmp_path_factory):
    """Every stage filled: a mirrored graph with a slid handle, shape edits and a rest surface."""
    vertices, triangles = _bone(engine)
    path = tmp_path_factory.mktemp("source") / "bone.stl"
    _stl(path, vertices[triangles])
    source = prep.import_source(engine, path, prep.ImportSettings())
    preparation = prep.prepare(source, prep.default_identity(source), target=3000)
    inputs, prepared_state = _inputs(path, source, preparation), _preparation(preparation)
    working = prepared_state.working
    graph_state, built = _graph(engine, working)
    shape = _shape(preparation.working, built)
    identity = scp.new_identity(inputs, working.vertices)
    return scp.GraphScp(identity, inputs, prepared_state, graph_state, shape)


def test_save_open_save_gives_an_identical_file(document, tmp_path):
    first, second = tmp_path / "first.afgraph", tmp_path / "second.afgraph"
    codec.save(first, document)
    codec.save(second, codec.load(first))
    assert first.read_bytes() == second.read_bytes()
    assert codec.encode(document) == first.read_bytes()
    assert sorted(path.name for path in tmp_path.iterdir()) == ["first.afgraph", "second.afgraph"]


def test_an_opened_file_holds_the_same_document(document):
    opened = codec.decode(codec.encode(document))
    assert opened.identity == document.identity and opened.inputs == document.inputs
    assert opened.graph.rules == document.graph.rules
    assert opened.preparation.mirror == document.preparation.mirror
    for name, values in document.graph.built.items():
        assert np.array_equal(opened.graph.built[name], values), name
    assert np.array_equal(opened.shape.controls, document.shape.controls)
    assert np.array_equal(opened.shape.rest.sources, document.shape.rest.sources)
    assert opened.graph.raw.version == document.graph.raw.version


def test_joint_inputs_skip_embedded_mesh_and_preserve_raw_graph(document, monkeypatch):
    archive = codec.encode(document)
    read = zipfile.ZipFile.read

    def tracked(self, name, *args, **kwargs):
        assert name.startswith(("arrays/raw/", "arrays/working/")) or name == codec.MANIFEST
        return read(self, name, *args, **kwargs)

    monkeypatch.setattr(zipfile.ZipFile, "read", tracked)
    preparation, raw = codec.graph_inputs(archive)
    assert preparation.mirror == document.preparation.mirror
    assert np.array_equal(preparation.working.vertices, document.preparation.working.vertices)
    for key in codec.RAW:
        np.testing.assert_array_equal(getattr(raw, key), getattr(document.graph.raw, key))


def test_joint_inputs_reject_invalid_and_incomplete_graphs(document):
    archive = codec.encode(document)
    with pytest.raises(ValueError, match="newer"):
        codec.graph_inputs(_rewrite(archive, lambda row: row.update(version=[4, 0])))
    with pytest.raises(ValueError, match="complete"):
        codec.graph_inputs(_rewrite(archive, lambda row: row["inputs"].update(file_name="gone")))
    with pytest.raises(ValueError, match="no graph"):
        codec.graph_inputs(codec.encode(replace(document, graph=None, shape=None)))


def test_an_opened_file_restores_the_graph_and_shape_without_rebuilding(engine, document):
    opened = codec.decode(codec.encode(document))
    mesh = (opened.preparation.working.vertices, opened.preparation.working.triangles)
    restored = bone_graph.restore(engine, opened.graph.built, mesh, opened.graph.twins)
    original = bone_graph.restore(engine, document.graph.built, mesh, document.graph.twins)
    shaped = (
        graph_shape.bind(graph, state.rest).deform(state.controls)
        for graph, state in ((restored, opened.shape), (original, document.shape))
    )
    assert np.array_equal(*shaped)


def test_a_preparation_file_has_no_later_stages(document):
    early = replace(document, graph=None, shape=None)
    early = replace(early, preparation=replace(early.preparation, working=None, reduction=None))
    opened = codec.decode(codec.encode(early))
    assert opened.graph is None and opened.shape is None and opened.preparation.working is None
    assert codec.encode(opened) == codec.encode(early)


def test_newer_damaged_and_foreign_files_are_refused(document):
    data = codec.encode(document)
    with pytest.raises(ValueError, match="newer"):
        codec.decode(_rewrite(data, lambda manifest: manifest.update(version=[4, 0])))
    with pytest.raises(ValueError, match="graph SCP file"):
        codec.decode(_rewrite(data, lambda manifest: manifest.update(format="other")))
    with pytest.raises(ValueError, match="content hash"):
        codec.decode(_rewrite(data, lambda manifest: manifest["inputs"].update(sha256="0")))
    with pytest.raises(ValueError, match="complete"):
        codec.decode(_rewrite(data, lambda manifest: manifest.update(shape=manifest["graph"])))
    with pytest.raises(ValueError, match="plain file name"):
        codec.encode(replace(document, inputs=replace(document.inputs, file_name="../bone.stl")))


def test_files_from_before_control_identities_are_refused(document):
    data = codec.encode(document)
    for version in ([1, 0], [2, 0]):
        with pytest.raises(ValueError, match="0.5.1 is the last build"):
            codec.decode(_rewrite(data, lambda manifest: manifest.update(version=version)))


def test_control_values_and_the_fk_root_are_stored_by_identity(document):
    manifest = json.loads(zipfile.ZipFile(io.BytesIO(codec.encode(document))).read(codec.MANIFEST))
    identities = control_keys.keys(document.graph.built)
    assert manifest["shape"]["controls"] == {identities[2].text(): list(CHANGED)}
    assert manifest["graph"]["fk_root"] == identities[3].text()
    assert codec.decode(codec.encode(document)).graph.fk_root == 3


def test_a_control_value_for_a_missing_control_is_refused(document):
    def unknown(manifest):
        manifest["shape"]["controls"]["k999999"] = list(CHANGED)

    with pytest.raises(ValueError, match="k999999 is not in the built graph"):
        codec.decode(_rewrite(codec.encode(document), unknown))


def test_a_failed_save_keeps_the_previous_file(document, tmp_path):
    path = tmp_path / "bone.afgraph"
    codec.save(path, document)
    before = path.read_bytes()
    broken = replace(document, graph=replace(document.graph, threshold=float("nan")))
    with pytest.raises(ValueError):
        codec.save(path, broken)
    assert path.read_bytes() == before and [item.name for item in tmp_path.iterdir()] == [path.name]


def _preparation(preparation):
    working = scp.working(preparation.working.array(0), preparation.working.array(3))
    mirror, report = prep.Mirror(PLANE, SOURCE), preparation.report
    return scp.PreparationState(
        prep.DEFAULT_REPAIR, report, 3000, preparation.reduction, working, mirror
    )


def _inputs(path, source, preparation):
    data = path.read_bytes()
    return scp.Inputs(
        path.name, data, scp.content_hash(data), preparation.identity, source.settings
    )


def _graph(engine, working):
    raw = skeleton.extract(engine, working.vertices, working.triangles)
    prepared = bone_graph.PreparedGraph(engine, raw, working.vertices, working.triangles)
    graph = prepared.mirrored((*PLANE.point, *PLANE.normal), SOURCE)
    built = graph.build(1.0)
    twins, points = built.control_twins(), built.arrays["control_points"].reshape(-1, 3)
    control = int(np.flatnonzero(built.arrays["control_kind"] == 2)[0])
    move = (graph, 1.0, bone_graph.Rules(), PLANE, twins, control, points[control] + 0.1)
    rules = mirroring.mirrored_slide(*move)
    built = graph.build(1.0, rules)
    state = scp.GraphState(raw, 1.0, rules, True, 3, built.arrays, built.control_twins())
    return state, built


def _shape(working, built):
    controls = bone_skin.rest_controls(len(built.arrays["control_kind"]))
    controls[2] = CHANGED
    rest = graph_shape.rest_surface(working, graph_shape.SurfaceSettings(800, 12))
    return scp.ShapeState(controls, scp.FK, graph_shape.SurfaceSettings(800, 12), rest)


def _rewrite(data, change):
    """The same archive with its manifest changed."""
    source, target = zipfile.ZipFile(io.BytesIO(data)), io.BytesIO()
    with zipfile.ZipFile(target, "w") as archive:
        for name in source.namelist():
            content = source.read(name)
            if name == codec.MANIFEST:
                manifest = json.loads(content)
                change(manifest)
                content = json.dumps(manifest).encode("utf-8")
            archive.writestr(name, content)
    return target.getvalue()
