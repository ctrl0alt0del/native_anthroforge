"""Native solidify against Blender 5.0.1 shells; skeletal volumes thicken open sheets with it."""

import json
from pathlib import Path

import numpy as np
import pytest

from anthroforge.application.construction_codec import tuples
from anthroforge.core.solidify import SolidifySettings
from anthroforge.native import construction as native
from anthroforge.native.mesh import GeometryEngine

FIXTURES = Path(__file__).parent / "fixtures/primitives"
REFERENCE = json.loads((FIXTURES / "blender501_deformers.json").read_text())
SHELLS = json.loads((FIXTURES / "blender501_shells.json").read_text())


@pytest.fixture(scope="module")
def engine():
    return GeometryEngine()


def shell(engine, case):
    faces = REFERENCE["faces"]
    mesh = engine.create_mesh(
        REFERENCE["vertices"], np.concatenate(faces), np.cumsum([0, *map(len, faces)])
    )
    return native.solidify(mesh, SolidifySettings(**tuples(case["options"])), 0)


@pytest.mark.parametrize("case", SHELLS["cases"])
def test_shell_matches_blender(engine, case):
    result = shell(engine, case)
    np.testing.assert_allclose(result.array(0), np.asarray(case["expected"]), atol=2e-5)
    corners, offsets = result.array(1), result.array(2)
    native_faces = [corners[offsets[i] : offsets[i + 1]] for i in range(len(offsets) - 1)]
    assert {canonical_cycle(face) for face in native_faces} == {
        canonical_cycle(face) for face in case["faces"]
    }


def canonical_cycle(face):
    face = list(face)
    start = face.index(min(face))
    return tuple(face[start:] + face[:start])
