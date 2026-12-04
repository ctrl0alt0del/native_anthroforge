"""Compare application edits and margin-aware publication with the archived candidates."""

import os
import shutil
from unittest.mock import patch

import numpy as np
from compare_capture_policies import environment, save
from verify_weighted_integration import RESULTS

EXPECTED_CURRENT = {"Sternum": {0, 0.1, 1}, "Little_Toe": {0, 0.1, 1, 5, 10}}


def edit(session, name, delta):
    target = next(e for e in session.document.entities if e.name == name)
    ref = dict(target=target.id, path=["transform", "scale"], component=0)
    value = session.command("property.get", reference=ref)["value"]
    session.command("property.set", reference=ref, value=value * (1 + delta / 100))
    session.wait(120)


def observed(session, name, delta):
    from anthroforge.application import guide_attachment_audit

    original = guide_attachment_audit.run
    candidates = []

    def audit(request, shell):
        candidates.append(shell.array(0).copy())
        return original(request, shell)

    with patch.object(guide_attachment_audit, "run", audit):
        edit(session, name, delta)
    assert candidates, "No application attachment candidate reached the audit"
    return candidates[-1]


def compare(session, name, bone, delta):
    stage = session.document.guiding_surface.layers[0].stage
    points = observed(session, name, delta)
    stored = RESULTS / "measurements" / f"{bone}-app-scale{delta}" / "latest.bin"
    expected = np.fromfile(stored, "<f8").reshape(-1, 3)
    error = float(np.max(np.abs(points - expected)))
    np.testing.assert_allclose(points, expected, atol=1e-10, rtol=0)
    final = session.document.guiding_surface.layers[0].stage
    layer = session.command("guide.inspect")["layers"][0]
    accepted = delta in EXPECTED_CURRENT[name]
    assert final.attachment == stage.attachment and (final.asset != stage.asset) == accepted
    assert layer["current"] == accepted, layer
    return dict(case=name, delta=delta, error=error, retained=not accepted, current=accepted)


def cases(replay, backend):
    capture = replay.causal.capture
    os.environ["ANTHROFORGE_ATTACHMENT_BACKEND"] = backend
    results = []
    for name, bone in (("Sternum", 25), ("Little_Toe", 16)):
        session = capture.Session("Weighted application edit")
        working = RESULTS / f"{name}-{backend}.anthroforge"
        shutil.copyfile(RESULTS / "weighted.anthroforge", working)
        try:
            session.command("open", path=str(working))
            session.wait(120)
            results.append(dict(backend=backend, **compare(session, name, bone, 10)))
        finally:
            session.close()
    return results


if __name__ == "__main__":
    replay, _ = environment(RESULTS)
    save("application-edits.json", cases(replay, "cpu") + cases(replay, "cuda"), RESULTS)
