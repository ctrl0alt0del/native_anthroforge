"""Procedural graph SCP fixtures (`tools/make_graph_fixtures.py`) added to a test session.

Tests that need a bone only as geometry for another feature use these, so that removing the
other SCP kinds (milestone 3, stage D) deletes only the tests of removed behaviour."""

from pathlib import Path

import numpy as np

from tests.conftest import wait_for_geometry

GRAPHS = Path(__file__).resolve().parent / "data" / "graphs"
NAMES = ("capsule", "box", "small_box", "branched")


def graph_path(name: str = "capsule") -> Path:
    if name not in NAMES:
        raise ValueError(f"Unknown graph fixture {name!r}; choose one of {NAMES}.")
    return GRAPHS / f"{name}.afgraph"


def add_graph(session, name: str = "capsule", parent: str = "", label: str = "") -> str:
    """A graph SCP of the named fixture, with its accepted mesh and its dependents settled."""
    path = str(graph_path(name))
    target = session.command("import", path=path, units=1, parent=parent, name=label)
    wait_for_geometry(session, target["entity_id"])
    session.wait()
    return target["entity_id"]


def surface_point(session, entity: str, x: float, y: float) -> np.ndarray:
    """Where a downward ray at (x, y) first meets the entity's accepted surface, in world space.

    Graph SCP surfaces are skinned approximations, so tests read heights instead of assuming
    an exact face (the box fixture's top lies within 1e-4 of z = 0.5)."""
    item = session.document.entity(entity)
    mesh = session.assets[item.asset].mesh
    hit = session.engine.pick(mesh, item.matrix, [x, y, 100.0], [0, 0, -1])
    if hit is None:
        raise ValueError(f"No surface below ({x}, {y}).")
    return np.array(hit[4:7])
