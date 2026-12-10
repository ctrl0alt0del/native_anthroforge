"""The committed graph fixtures are current and become ready graph SCPs."""

import tempfile
from pathlib import Path

import pytest

from anthroforge.application import graph_editor
from anthroforge.native.mesh import GeometryEngine
from tests.graph_fixtures import NAMES, add_graph, graph_path
from tools import make_graph_fixtures


@pytest.mark.parametrize("name", NAMES)
def test_committed_fixture_matches_a_fresh_build(name, tmp_path):
    """Rebuild with tools/make_graph_fixtures.py when this fails after a format change."""
    with tempfile.TemporaryDirectory() as folder:
        state = make_graph_fixtures.build(GeometryEngine(), name, Path(folder))
    graph_editor.save(state, tmp_path / "fresh.afgraph")
    assert (tmp_path / "fresh.afgraph").read_bytes() == graph_path(name).read_bytes()


@pytest.mark.parametrize("name", NAMES)
def test_shipped_example_matches_the_test_fixture(name):
    shipped = make_graph_fixtures.OUTPUTS[1] / f"{name}.afgraph"
    assert shipped.read_bytes() == graph_path(name).read_bytes()


@pytest.mark.parametrize("name", NAMES)
def test_fixture_becomes_a_ready_graph_scp_under_its_parent(session, name):
    root = add_graph(session, "capsule", label="Root")
    child = add_graph(session, name, parent=root)
    item = session.document.entity(child)
    assert item.primitive.kind == "GRAPH" and item.parent == root
    assert session.assets[item.result.asset].mesh.counts[3] > 0


def test_unknown_fixture_is_refused():
    with pytest.raises(ValueError, match="Unknown graph fixture"):
        graph_path("sphere")
