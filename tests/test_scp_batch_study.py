"""Connected components authorize candidates. Geometry still controls joint acceptance."""

from dataclasses import replace

import numpy as np
import pytest

from anthroforge.application import skin_builder_configuration as builders
from anthroforge.core.document import Document
from anthroforge.core.entities import SCP
from anthroforge.core.skin_avbd_settings import AvbdConfiguration, AvbdContributor
from tools.experiments.scp_guide_batches import reflection, tree


def fork(declarations=()):
    names = (("root", ""), ("group", "root"), ("a", "group"), ("b", "group"), ("nested", "a"))
    doc = Document(entities=tuple(SCP(key, id=key, parent=parent) for key, parent in names))
    rows = tuple(AvbdContributor(key, build_mode=mode) for key, mode in declarations)
    return replace(
        doc,
        guiding_surface=builders.store(
            doc.guiding_surface, "AVBD", AvbdConfiguration(contributors=rows)
        ),
    )


def test_tree_preserves_nested_declared_regions_and_empty_groups():
    doc = fork((("root", "FILL"), ("a", "FILL"), ("nested", "FOLLOW")))
    assert tree.components(doc) == {
        "root": ["root", "group", "b"],
        "a": ["a"],
        "nested": ["nested"],
    }
    assert tree.fill_subtree(doc, "root", {"root", "a", "b", "nested"}) == (["root", "b"], [(0, 1)])


def test_undeclared_sibling_bridges_are_not_added_to_edge_list():
    members, edges = tree.fill_subtree(fork(), "root", {"root", "a", "b", "nested"})
    assert {(members[a], members[b]) for a, b in edges} == {
        ("root", "a"),
        ("a", "nested"),
        ("root", "b"),
    }


def test_waves_keep_dependencies_and_physical_mirror_members():
    ids = ("root", "a", "a", "nested", "b", "b")
    steps = [{"source": {"owner": key}} for key in ids]
    assert tree.schedule(fork(), steps, None) == [[0], [1, 2], [3], [4, 5]]
    assert tree.schedule(fork(), steps, 4) == [[0], [1, 2], [3, 4, 5]]
    assert tree.schedule(fork(), steps, 1) == [[i] for i in range(6)]


def paired_cap():
    plane = [0, 0, 1, 0, 0, 2]
    rim = np.array([[0, 0, 2], [2, 0, 2], [0, 2, 2]], dtype=float)
    points = np.vstack((rim, [0.4, 0.4, 3]))
    cap = np.array([[0, 1, 3], [1, 2, 3], [2, 0, 3]])
    parent = np.vstack((rim, reflection.reflect(rim, plane), [3, 2, 0.3]))
    retained = np.array([[0, 3, 6], [3, 4, 6]])
    return (parent, retained), (points, cap), plane


def test_pair_uses_parent_ids_and_preserves_asymmetric_neighbors():
    parent, patch, plane = paired_cap()
    v, f = reflection.pair(parent, patch, plane, [0, 1, 2], [3, 4, 5], 1e-10)
    np.testing.assert_array_equal(v[:7], parent[0])
    np.testing.assert_array_equal(f[:2], parent[1])
    np.testing.assert_array_equal(
        reflection.reflect(v[f[2:5].ravel()], plane), v[f[5:, ::-1].ravel()]
    )
    with pytest.raises(ValueError, match="does not match"):
        reflection.pair(parent, patch, plane, [0, 1, 2], [4, 3, 5], 1e-10)


def test_center_plane_weld_is_shared_by_both_halves():
    _, (points, cap), _ = paired_cap()
    root = (points[:3], np.empty((0, 3), dtype=int))
    v, f = reflection.pair(root, (points, cap), [0, 0, 2, 0, 0, 1], [0, 1, 2], [0, 1, 2], 0)
    assert (v.shape, f.shape) == ((5, 3), (6, 3))
    assert reflection.boundary_vertices(f).size == 0
