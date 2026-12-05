"""Automatic source conversion through the packaged, Qt-free command catalogue."""

import json

from construction_portable import request


def automatic_construction(executable, cwd, invoke):
    script = cwd / "automatic-construction.json"
    script.write_text(json.dumps(commands()), encoding="utf-8")
    output = invoke(executable, cwd, "--cli", "run", script.name)
    replies = [json.loads(line) for line in output.splitlines()]
    assert all(row["ok"] for row in replies), replies
    state = json.loads(invoke(executable, cwd, "--cli", "inspect", "automatic.anthroforge"))
    verify(state)


def commands():
    return [
        dict(id="bone", **request("import", path="examples/primitives/cube.obj", units=1)),
        request("wait"),
        *curves(),
        request("tissue.create", fibers=["$firstFiber", "$secondFiber"], name="Sheet"),
        request("wait"),
        dict(id="point", **request("construction.point.create", guided=True, position=[0, 0, 0.8])),
        dict(id="anchor", **request("anchor.create", source="$point")),
        request("tissue.create", source="$anchor.object_id", preset="CLOSED_BULK"),
        request("wait"),
        request("save", path="automatic.anthroforge", blocked_policy="wait"),
    ]


def curves():
    return [
        dict(id="first", **request("curve.create", engine="GEODESIC", name="First", points=points(-0.2))),
        dict(id="second", **request("curve.create", engine="GEODESIC", name="Second", points=points(0.2))),
        request("wait"),
        dict(id="firstFiber", **request("fiber.create", curve="$first")),
        dict(id="secondFiber", **request("fiber.create", curve="$second")),
        request("tissue.create", source="$firstFiber", preset="RIM"),
        request("wait"),
    ]


def points(y):
    return [dict(position=[x, y, z]) for x, z in [(-0.4, 0.7), (0, 0.8), (0.4, 0.7)]]


def verify(state):
    rows = [row["state"] for row in state["objects"]]
    tissues = [row for row in rows if "source" in row and "parts" in row]
    assert len(tissues) == 3
    lookup = {r["state"]["id"]: r["kind"] for r in state["objects"]}
    for tissue in tissues:
        assert tissue["result"]["status"] == "ready" and tissue["result"]["asset"]
        source = lookup[tissue["source"]]
        assert source in {"guide_fiber", "guide_anchor", "guide_membrane"}
    assert not state["save_blocked"]
