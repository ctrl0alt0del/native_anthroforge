from pathlib import Path
from time import monotonic, sleep

import pytest

from anthroforge.application.session import Session

CUBE = Path(__file__).resolve().parents[1] / "examples/primitives/cube.obj"


def wait_until(session, ready, seconds=5):
    deadline = monotonic() + seconds
    while True:
        session.scheduler.tick()
        if ready():
            return
        if monotonic() >= deadline:
            raise AssertionError(f"Timed out in {ready.__name__}: {session.scheduler.errors}")
        sleep(0.002)


def wait_for_geometry(session, target):
    def accepted():
        entity = session.document.index.entities.get(target)
        return entity is not None and entity.result.status == "ready" and entity.result.asset

    wait_until(session, accepted)


@pytest.fixture(autouse=True)
def isolated_preferences(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROFORGE_PREFERENCES_PATH", str(tmp_path / "preferences.json"))


@pytest.fixture(autouse=True)
def bounded_skin_workers(monkeypatch):
    from anthroforge.application import worker_memory

    monkeypatch.setattr(worker_memory, "budget", lambda: 64 * 1024**2)


@pytest.fixture
def session():
    value = Session("Fixture")
    yield value
    value.close()


@pytest.fixture
def assembly(session):
    """A box graph SCP (half extents 1.25, 0.75, 0.5) with a capsule graph child beside it."""
    from tests.graph_fixtures import add_graph

    root = add_graph(session, "box")
    child = add_graph(session, "capsule", parent=root)
    session.command("scp.transform", entity=child, values=[7, 0, 0, 0, 0, 0, 1, 1, 1])
    session.command("wait")
    return root, child


@pytest.fixture
def cube_assembly(session):
    """Imported cubes, for tests of behaviour that stage D removes with mesh import."""
    root = session.command("import", path=str(CUBE), units=1.0)["entity_id"]
    session.command("wait")
    child = session.command("import", path=str(CUBE), units=0.2, parent=root)["entity_id"]
    session.command("wait")
    session.command("scp.transform", entity=child, values=[1, 0, 0, 0, 0, 0, 1, 1, 1])
    session.command("wait")
    return root, child
