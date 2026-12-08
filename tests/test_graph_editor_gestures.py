"""Viewport gestures of the graph editor (specification §5.2): a dragged handle slides to the
point of its branch nearest the view ray and stops short of its neighbours."""

import numpy as np

from anthroforge.desktop import graph_editor_gestures as gestures
from tests.test_native_bone_graph import _middle_handle, built  # noqa: F401 (fixture)

ACROSS = (-1.0, 0.0, 0.0)  # A view ray across the capsule's axis, which runs along z.


def test_a_dragged_handle_slides_along_its_branch(built):  # noqa: F811
    _, graph, _ = built
    handle = _middle_handle(graph)
    point = graph.arrays["control_points"][handle]
    slid = gestures.slid_point(graph.arrays, handle, point + (5.0, 0.0, 0.4), ACROSS)
    assert abs(slid[2] - point[2] - 0.4) < 0.03
    assert np.linalg.norm(slid[:2] - point[:2]) < 0.05


def test_a_dragged_handle_stops_short_of_its_neighbours(built):  # noqa: F811
    _, graph, _ = built
    arrays, handle = graph.arrays, _middle_handle(graph)
    first, last = arrays["control_offsets"][arrays["control_owner"][handle] :][:2]
    ids = list(arrays["control_ids"][first:last])
    j = ids.index(handle)
    low, high = sorted(arrays["control_points"][[ids[j - 1], ids[j + 1]], 2])
    for reach in (1e3, -1e3):
        point = arrays["control_points"][handle] + (5.0, 0.0, reach)
        assert low < gestures.slid_point(arrays, handle, point, ACROSS)[2] < high
