"""Blender 5.0.1 reference matrices for origin following, with and without rotation.

The reference holds 72 mode/follow/scale combinations; since 0.5.2 an SCP child follows only its
parent's origin (milestone 3 stage D part 3), so only the origin-to-origin cases apply.
"""

import json
from dataclasses import replace
from pathlib import Path
from threading import Event

import numpy as np
import pytest

from anthroforge.native.attachments import capture, propagate
from tools.check_addon_parity import pair

REFERENCE = json.loads((Path(__file__).parent / "fixtures/addon_attachments.json").read_text())
ORIGIN = dict(parent_mode="OBJECT_ORIGIN", child_mode="OBJECT_ORIGIN", strategy="AUTO")
CASES = [c for c in REFERENCE["cases"] if ORIGIN.items() <= c["settings"].items()]


@pytest.fixture
def reference_mesh(session):
    faces = np.array(REFERENCE["faces"], dtype=np.int64)
    return session.engine.create_mesh(REFERENCE["vertices"], faces.ravel(), np.arange(5) * 3)


@pytest.mark.parametrize("case", CASES)
def test_attachment_matches_blender_reference(session, reference_mesh, case):
    engine, meshes = session.engine, {"mesh": reference_mesh}
    parent, child = pair(case)
    child = capture(engine, child, parent, meshes)
    parent = replace(parent, matrix=tuple(case["target"]))
    actual = propagate(engine, [parent, child], meshes, {child.id}, Event())[1]
    assert actual.matrix == pytest.approx(case["expected"], abs=3e-5)
