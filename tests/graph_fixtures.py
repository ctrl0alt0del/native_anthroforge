"""Procedural graph SCP fixtures (`tools/make_graph_fixtures.py`) added to a test session.

Tests that need a bone only as geometry for another feature use these, so that removing the
other SCP kinds (milestone 3, stage D) deletes only the tests of removed behaviour."""

from pathlib import Path

from tests.conftest import wait_for_geometry

GRAPHS = Path(__file__).resolve().parent / "data" / "graphs"
NAMES = ("capsule", "box", "branched")


def graph_path(name: str = "capsule") -> Path:
    if name not in NAMES:
        raise ValueError(f"Unknown graph fixture {name!r}; choose one of {NAMES}.")
    return GRAPHS / f"{name}.afgraph"


def add_graph(session, name: str = "capsule", parent: str = "", label: str = "") -> str:
    """A graph SCP of the named fixture, with its accepted mesh ready."""
    path = str(graph_path(name))
    target = session.command("import", path=path, units=1, parent=parent, name=label)
    wait_for_geometry(session, target["entity_id"])
    return target["entity_id"]
