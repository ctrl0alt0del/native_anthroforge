"""Procedural graph SCP fixtures (`tools/make_graph_fixtures.py`) added to a test session.

Tests that need a bone only as geometry for another feature use these, so that removing the
other SCP kinds (milestone 3, stage D) deletes only the tests of removed behaviour."""

from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import numpy as np

from anthroforge.native.scene import entity_frame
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
    target = session.command("import", path=path, parent=parent, name=label)
    wait_for_geometry(session, target["entity_id"])
    session.wait()
    return target["entity_id"]


def mesh_scp(session, path, parent: str = "") -> str:
    """A graph SCP whose accepted surface is the given mesh file, for tests of surface checks
    that need geometry no graph builds (an open sheet, a self-crossing surface). Mesh files
    stopped becoming SCPs in 0.5.2, so the test swaps the accepted asset in directly."""
    from anthroforge.application.assets import Asset

    entity = add_graph(session, "box", parent=parent)
    key = str(uuid4())
    session.assets[key] = Asset(session.engine.import_mesh(Path(path), 1, False), "", "", 1, False)
    item = session.document.entity(entity)
    item = replace(item, result=replace(item.result, asset=key))
    entities = tuple(item if e.id == entity else e for e in session.document.entities)
    session.replace_document(entities=entities)
    session.wait()
    return entity


def surface_point(session, entity: str, x: float, y: float) -> np.ndarray:
    """Where a downward ray at (x, y) first meets the entity's accepted surface, in world space.

    Graph SCP surfaces are skinned approximations, so tests read heights instead of assuming
    an exact face (the box fixture's top lies within 1e-4 of z = 0.5)."""
    item = session.document.entity(entity)
    mesh = session.assets[item.result.asset].mesh
    hit = session.engine.pick(mesh, entity_frame(session.engine, item), [x, y, 100.0], [0, 0, -1])
    if hit is None:
        raise ValueError(f"No surface below ({x}, {y}).")
    return np.array(hit[4:7])


def attach_target(session, target: str) -> str:
    """In these fixtures a bone denotes the first accepted skeletal checkpoint."""
    if target in session.document.index.entities:
        return session.document.guiding_surface.layers[0].id
    return target


def bend(session, entity: str, z: float = 0.08) -> None:
    """A geometry edit: move the graph SCP's first control up by z (`graph.controls.set`)."""
    key = session.document.entity(entity).construction.keys[0]
    row = (0.0, 0.0, z, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0)
    session.command("graph.controls.set", entity=entity, controls={key.text(): row})
