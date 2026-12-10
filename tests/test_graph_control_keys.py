"""Persistent graph control identities (architecture_052 A2): derived from the raw graph, distinct,
unchanged for controls a rebuild keeps, and stable as text."""

from dataclasses import replace

import numpy as np
import pytest

from anthroforge.application import graph_control_keys as control_keys
from anthroforge.application import graph_scp_file as codec
from anthroforge.application.graph_editor import prepared_graph
from anthroforge.core.graph_controls import KeyControl, MidControl, parse
from anthroforge.native.mesh import GeometryEngine
from tests.graph_fixtures import graph_path


@pytest.fixture(scope="module")
def engine():
    return GeometryEngine()


@pytest.fixture(scope="module")
def branched(engine):
    document = codec.load(graph_path("branched"))
    return document, prepared_graph(engine, document)


def test_controls_are_named_by_raw_key_nodes_and_branch_order(branched):
    document, _ = branched
    arrays = document.graph.built
    identities = control_keys.keys(arrays)
    assert len(set(identities)) == len(identities) == len(arrays["control_kind"])
    ends = {KeyControl(int(node)) for node in arrays["key_nodes"]}
    assert {key for key in identities if isinstance(key, KeyControl)} == ends
    for key in identities:
        assert parse(key.text()) == key
        if isinstance(key, MidControl):
            assert KeyControl(key.node_a) in ends and KeyControl(key.node_z) in ends


def test_removing_a_branch_keeps_the_identity_and_place_of_every_other_end(branched):
    document, prepared = branched
    graph = document.graph
    arrays = graph.built
    leaves = [int(n) for k, n in enumerate(arrays["key_nodes"]) if arrays["key_degree"][k] == 1]
    rules = replace(graph.rules, suppress=(*graph.rules.suppress, leaves[0]))
    smaller = prepared.build(graph.threshold, rules).arrays
    before, after = _points(arrays), _points(smaller)
    for node in leaves[1:]:
        assert np.allclose(before[KeyControl(node)], after[KeyControl(node)])
    assert KeyControl(leaves[0]) not in after


def test_handles_count_from_the_lower_key_node_and_parallel_branches_differ():
    arrays = _loop()
    identities = control_keys.keys(arrays)
    assert identities[2:4] == (MidControl(3, 7, 1, 10), MidControl(3, 7, 0, 10))
    assert identities[4] == MidControl(3, 7, 0, 20)
    assert identities[4].text() == "m3-7~20.0" and parse("m3-7~20.0") == identities[4]


def test_sparse_values_hold_only_edited_controls_and_refuse_unknown_keys(branched):
    document, _ = branched
    identities = control_keys.keys(document.graph.built)
    rows = control_keys.dense(identities, ())
    rows[1, 0] = 0.25
    values = control_keys.sparse(identities, rows)
    assert values == ((identities[1], (0.25, 0.0, 0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0)),)
    assert np.array_equal(control_keys.dense(identities, values), rows)
    with pytest.raises(ValueError, match="k999999"):
        control_keys.dense(identities, ((KeyControl(999999), values[0][1]),))


def _points(arrays):
    identities = control_keys.keys(arrays)
    return dict(zip(identities, arrays["control_points"].reshape(-1, 3), strict=True))


def _loop():
    """Two junctions (raw nodes 7 and 3) joined by two branches, the first stored from 7."""
    ints = lambda *values: np.array(values, np.int64)  # noqa: E731
    return {
        "key_nodes": ints(7, 3),
        "branch_keys": ints(0, 1, 1, 0).reshape(-1, 2),
        "branch_kind": ints(1, 1),
        "control_kind": ints(1, 1, 2, 2, 2),
        "control_owner": ints(0, 1, 0, 0, 1),
        "control_offsets": ints(0, 4, 7),
        "control_ids": ints(0, 2, 3, 1, 1, 4, 0),
        "control_arc": np.array([0.0, 1.0, 2.0, 3.0, 0.0, 1.5, 3.0]),
        "path_offsets": ints(0, 3, 6),
        "paths": ints(7, 10, 3, 3, 20, 7),
    }
