"""Shortcut formulas on a Parametric curve beside a graph SCP, through the packaged executable."""

import io
import json
from zipfile import ZipFile

import numpy as np

from anthroforge.application.storage import GRAPH_VERSION


def shortcuts(executable, cwd, invoke):
    requests = json.loads((cwd / "examples/shortcuts_parametric.json").read_text())
    requests = [r for r in requests if r["operation"] != "save"]
    requests.extend(subject_requests())
    (cwd / "shortcuts.json").write_text(json.dumps(requests))
    output = invoke(executable, cwd, "--cli", "run", "shortcuts.json")
    rows = [json.loads(row) for row in output.splitlines() if row.startswith("{")]
    verify_results(rows)
    geometry(cwd / "shortcuts.anthroforge")
    state = json.loads(invoke(executable, cwd, "--cli", "inspect", "shortcuts.anthroforge"))
    render(executable, cwd, invoke, state)


def subject_requests():
    """A graph SCP to render beside the curve: SCPs no longer consume curves since 0.5.2."""
    subject = request("import", path="examples/graphs/capsule.afgraph")
    return [
        dict(id="subject", **subject),
        request("wait"),
        *inspection_requests(),
        request("save", path="shortcuts.anthroforge", blocked_policy="wait"),
    ]


def inspection_requests():
    return [
        dict(id="inspect_" + name, **request("shortcut." + name, shortcut="$radius_driver"))
        for name in ("effects", "formulas", "attachment_policy", "progress")
    ]


def verify_results(rows):
    assert rows and all(row["ok"] for row in rows), rows
    results = {r["id"]: r["result"] for r in rows if "id" in r}
    assert results["radius_result"]["value"] == 0.05
    assert results["inspect_effects"]["total"] > 0
    assert results["inspect_formulas"]["rows"][0]["inputs"][0]["captured_value"] == 0.05
    assert results["inspect_progress"]["state"] == "complete"


def request(operation, **arguments):
    return dict(operation=operation, arguments=arguments)


def geometry(path):
    with ZipFile(path) as archive:
        state = json.loads(archive.read("manifest.json"))
        assert state["version"] == GRAPH_VERSION
        curve = state["document"]["objects"][0]["state"]
        key = curve["result"]["asset"]
        points = np.load(io.BytesIO(archive.read(f"paths/{key}/samples.npy")))
        np.testing.assert_allclose(np.linalg.norm(points[:, :2], axis=1), 0.05, atol=1e-14)
        assert len(points) == 64 and curve["engine_settings"]["kind"] == "PARAMETRIC"
        assert state["document"]["entities"][0]["result"]["asset"]


def inspection_view(state):
    return dict(
        camera=[0, 0, 0, 70, 0, 0, 0.25],
        orthographic=True,
        workspace=0,
        selected=state["entities"][0]["id"],
        editing=False,
    )


def render(executable, cwd, invoke, state):
    (cwd / "shortcuts-view.json").write_text(json.dumps(inspection_view(state)))
    capture = ("--cli", "render", "shortcuts.anthroforge", "shortcuts.png")
    invoke(
        executable,
        cwd,
        *capture,
        "--revision",
        str(state["revision"]),
        "--view",
        "shortcuts-view.json",
    )
    verify_capture(cwd)


def verify_capture(cwd):
    report = json.loads((cwd / "shortcuts.png.json").read_text())
    assert report["captured"] and not report["window_visible"]
    assert report["scene"]["vertices"] > 0
