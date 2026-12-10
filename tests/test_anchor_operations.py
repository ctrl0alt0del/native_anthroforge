"""Free construction Points: document edits and undo.

Points attached to SCP surfaces went in 0.5.2 (milestone 3 stage D part 5); a Point lies on a guide
layer instead (test_guide_fiber_workflow).
"""

from anthroforge.core.points import Point


def test_point_only_document_edit_undo_and_native_position(session):
    key = session.command("construction.point.create", position=[1, 2, 3])
    assert isinstance(session.document.object(key), Point) and not session.document.entities
    session.command("construction.point.update", target=key, position=[3, 2, 1])
    assert session.document.object(key).position == (3, 2, 1)
    session.navigate(-1)
    assert session.document.object(key).position == (1, 2, 3)
