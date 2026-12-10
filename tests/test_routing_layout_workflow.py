"""Adaptive path evaluation preserves authored preferences, history and consumer topology."""

import pytest

from anthroforge.application import storage, surface_providers
from anthroforge.native import routing
from tests.graph_fixtures import add_graph
from tests.test_routing_layout import CASE, require_clear

pytestmark = pytest.mark.routed


def scene(session):
    session.command("preferences.set", routing_conversion_points="ALL_POINTS")
    parent = ""
    for surface in CASE["surfaces"]:
        parent = add_graph(session, "box", parent=parent)
        session.wait()
        session.command(
            "scp.transform", entity=parent, values=session.engine.decompose(surface["matrix"])
        )
        session.wait()
    key = session.command("curve.create", points=[dict(position=p) for p in CASE["points"]])
    session.wait()
    return key


def accepted(session, key):
    item = session.document.object(key)
    assert item.result.status == "ready", item.result.error
    targets = [item.id for item in session.document.entities[:2]]
    handles, matrices = surface_providers.inputs(
        session.engine, session.document, session.assets, targets
    )
    value = routing.Inputs(item, tuple(handles), tuple(matrices))
    path = session.resources.paths[item.result.asset].path
    require_clear(session, path, value)
    return path


def adaptive(session, key):
    session.command("curve.engine", curve=key, engine="ROUTED")
    session.wait()
    accepted(session, key)
    session.command("curve.engine_settings", curve=key, samples=4)
    session.wait()
    assert accepted(session, key).count > 4
    assert session.document.object(key).engine_settings.samples == 4


def test_direct_conversion_growth_undo_redo_and_roundtrip(session, tmp_path):
    key = scene(session)
    before = session.document.object(key).points
    adaptive(session, key)
    saved = tmp_path / "adaptive.anthroforge"
    session.command("save", path=str(saved), blocked_policy="wait")
    document, resources = storage.read_package(saved, session.engine)
    assert document.object(key).engine_settings.samples == 4
    assert resources.paths[document.object(key).result.asset].path.count > 4
    session.command("undo")
    assert session.document.object(key).engine_settings.samples == 64
    session.command("redo")
    session.wait()
    accepted(session, key)
    assert session.document.object(key).points == before
