"""Mirror plane (specification §4.2): the automatic fit recovers a known plane under any rigid
placement, the residual measures each side, and the fit is offered through Preparation. Mirror
half (§4.3) rebuilds a closed, exactly symmetric bone from the chosen side."""

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

from anthroforge.application import graph_preparation as prep
from anthroforge.native import bone_mirror
from anthroforge.native.mesh import GeometryEngine
from tests.test_native_bone_mesh import _mesh
from tests.test_native_skeleton import capsule

TURN = Rotation.from_rotvec([0.4, -0.9, 0.3]).as_matrix()
SHIFT = np.array([0.3, -2.0, 5.0])


@pytest.fixture(scope="module")
def engine():
    return GeometryEngine()


def test_fit_recovers_the_only_mirror_plane_of_a_placed_bone(engine):
    vertices, triangles = _bilateral()
    plane, residual = bone_mirror.fit(_mesh(engine, vertices @ TURN.T + SHIFT, triangles))
    expected = TURN[:, 0] * np.sign(TURN[np.argmax(np.abs(TURN[:, 0])), 0])
    assert np.allclose(plane.normal, expected, atol=1e-7)
    assert abs(np.dot(np.subtract(plane.point, SHIFT), expected)) < 1e-7
    assert residual.rms < 1e-7 and residual.positive < 1e-7 and residual.negative < 1e-7


def test_residual_grows_with_tilt_and_names_the_cleaner_side(engine):
    vertices, triangles = _bilateral()
    mesh = _mesh(engine, vertices, triangles)
    exact = bone_mirror.residual(mesh, across_x := bone_mirror.Plane((0, 0, 0), (1, 0, 0)))
    tilted = bone_mirror.residual(mesh, bone_mirror.Plane((0, 0, 0), (1, 0.1, 0)))
    assert exact.rms < 1e-9 < tilted.rms
    lumpy = vertices.copy()
    lumpy[lumpy[:, 0] > 0.3, 0] *= 1.3  # Swell the positive side only.
    swollen = bone_mirror.residual(_mesh(engine, lumpy, triangles), across_x)
    assert swollen.positive > swollen.negative and swollen.better_side == -1


def test_invalid_planes_are_refused(engine):
    mesh = _mesh(engine, *_bilateral())
    with pytest.raises(ValueError, match="Invalid mirror plane"):
        bone_mirror.residual(mesh, bone_mirror.Plane((0, 0, 0), (0, 0, 0)))


def test_preparation_offers_the_fit_and_the_live_residual(engine, tmp_path):
    vertices, triangles = _bilateral()
    path = tmp_path / "bone.obj"
    lines = [f"v {x} {y} {z}" for x, y, z in vertices]
    path.write_text("\n".join(lines + [f"f {a + 1} {b + 1} {c + 1}" for a, b, c in triangles]))
    source = prep.import_source(engine, path, prep.ImportSettings())
    preparation = prep.prepare(source, prep.default_identity(source))
    mirror, residual = prep.fit_mirror(preparation)
    assert np.allclose(mirror.plane.normal, (1, 0, 0), atol=1e-7) and mirror.side in (1, -1)
    assert prep.mirror_residual(preparation, mirror.plane) == residual
    half, report = prep.mirror_half(preparation, mirror)
    assert report.closed_manifold and bone_mirror.residual(half, mirror.plane).rms < 1e-9


def test_mirror_half_rebuilds_a_symmetric_closed_bone_from_one_side(engine):
    vertices, triangles = _bilateral()
    lumpy = vertices.copy()
    lumpy[lumpy[:, 0] > 0.3, 0] *= 1.3
    mesh = _mesh(engine, lumpy, triangles)
    plane = bone_mirror.Plane((0.0, 0.0, 0.0), (1.0, 0.0, 0.0))
    swollen, _ = bone_mirror.half(mesh, plane, 1)
    clean, report = bone_mirror.half(mesh, plane, -1)
    assert report.closed_manifold and report.welded > 0
    assert bone_mirror.residual(clean, plane).rms < 1e-12
    assert bone_mirror.residual(swollen, plane).rms < 1e-12
    assert swollen.bounds[3] == pytest.approx(-swollen.bounds[0])
    assert clean.bounds[3] < swollen.bounds[3]  # Each side's own width is kept.
    with pytest.raises(ValueError, match="side must be"):
        bone_mirror.half(mesh, plane, 0)


def _bilateral():
    """A capsule flattened and bent so that x = 0 is its only mirror plane."""
    vertices, triangles = capsule()
    x, y, z = vertices.T
    bent = np.column_stack([0.6 * x, y + 0.05 * (z - 5) ** 2 + 0.004 * (z - 5) ** 3, z])
    return bent, triangles
