import json
import subprocess
import sys
from time import monotonic, sleep

import pytest

from tests.graph_fixtures import graph_path


@pytest.fixture
def server():
    process = subprocess.Popen(
        [sys.executable, "-m", "anthroforge", "serve"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    yield process
    process.stdin.close()
    process.wait(timeout=10)
    assert process.returncode == 0, process.stderr.read()


def request(server, operation, **arguments):
    server.stdin.write(json.dumps(dict(operation=operation, arguments=arguments)) + "\n")
    server.stdin.flush()
    response = json.loads(server.stdout.readline())
    assert response["ok"], response
    return response["result"]


def test_headless_server_publishes_while_waiting_for_input(server):
    request(server, "import", path=str(graph_path("box")))
    result = published(server)
    assert result["entity_count"] == 1 and not result["save_blocked"]
    request(server, "scp.rename", entity=result["entities"][0]["id"], name="Renamed")
    assert request(server, "inspect")["entities"][0]["name"] == "Renamed"


def published(server):
    deadline = monotonic() + 15
    while monotonic() < deadline:
        sleep(0.05)
        result = request(server, "inspect")
        if result["entity_count"] == 1 and not result["save_blocked"]:
            return result
    pytest.fail("The headless server did not publish background results while idle.")


def test_batch_splits_curve_referenced_from_inspection(session):
    from anthroforge.authoring import dispatch

    key = session.command("curve.create")
    results = {"definition": session.command("object.inspect", target=key)}
    arguments = dict(curve="$definition.state.id", segment=0, parameter=0.5)
    response = dispatch(session, dict(operation="curve.subdivide", arguments=arguments), results)
    curve = session.document.object(key)
    assert len(curve.points) == 3 and curve.points[1].id == response["result"]
