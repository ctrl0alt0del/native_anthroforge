"""Block membership and physical bounds used by the isolated mirrored solver study."""

from pathlib import Path

import numpy as np

from tools.experiments.scp_guide_batches.paired_avbd import orbits, owned_patch, prepare


def paired_root():
    with np.load(Path(orbits.__file__).with_name("root_seed.npz")) as data:
        return data["vertices"], data["triangles"]


def test_root_schedule_covers_each_vertex_and_keeps_constraints_independent(tmp_path):
    v, f = paired_root()
    partner = orbits.eligible(v, f, 1e-9)
    path = tmp_path / "schedule.txt"
    assert orbits.write_plan(path, v, f, partner, 2) == 189
    assert np.array_equal(partner[partner], np.arange(len(v)))
    assert np.sum(partner == np.arange(len(v))) == 61
    canonical = np.where(v[:, 1] < 0, partner, np.arange(len(v)))
    groups = orbits.colors(f, canonical)
    assigned = {key: color for color, group in enumerate(groups) for key in group}
    for stencil in orbits.stencils(f):
        ids = set(canonical[list(stencil)])
        assert len({assigned[i] for i in ids}) == len(ids)


def test_asymmetric_and_rewound_triangles_cannot_supply_a_canonical_copy():
    v, f = paired_root()
    face = f[np.argmax(v[f, 1].mean(axis=1))]
    modified = v.copy()
    modified[face[0], 0] += 0.01
    assert orbits.eligible(modified, f, 1e-9)[face[0]] == -1
    swapped = f.copy()
    swapped[0] = swapped[0, ::-1]
    assert np.all(orbits.eligible(v, swapped, 1e-9)[f[0]] == -1)


def test_unilateral_triangle_can_exclude_a_point_far_from_its_corners():
    points = np.array([[0.0, 0.0, 0.0], [8.0, 0.0, 0.0], [0.0, 8.0, 0.0]])
    geom = points, np.array([[0, 1, 2]])
    near, far = owned_patch.outside(np.array([[2.0, 2.0, 0.05], [2.0, 2.0, 18.0]]), geom, 0.1)
    assert not near and far


def test_inset_control_preserves_the_center_plane_and_face_order():
    v, f = paired_root()
    data = prepare.inset(v, f)
    inserted = np.frombuffer(data, dtype="<f8", count=v.size, offset=12).reshape(v.shape)
    partner = orbits.eligible(v, f, 1e-9)
    np.testing.assert_allclose(inserted[partner], inserted * orbits.FLIP, atol=1e-12)
    np.testing.assert_array_equal(
        np.frombuffer(data, dtype="<i4", offset=12 + v.nbytes).reshape(f.shape), f
    )
