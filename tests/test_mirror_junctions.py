"""Required shared construction and seam constraints remain coherent across incident curves."""

import numpy as np

from tests.test_symmetric_construction import curve


def join(session, source, target):
    a, b = session.document.object(source), session.document.object(target)
    session.command(
        "junction.create",
        source=dict(curve=source, point=a.points[0].id),
        targets=[dict(curve=target, point=b.points[0].id)],
    )
    session.wait()


def test_editing_other_junction_member_respects_symmetric_seam_and_one_undo(session):
    loop = curve(session, [(0, 0, 0), (1, 1, 0), (0, 2, 0)], "POLYLINE")
    session.command("mirror.loop.create", curve=loop)
    session.wait()
    other = curve(session, [(0, 0, 0), (-1, 0, 0)], "POLYLINE")
    join(session, other, loop)
    before = [session.document.object(key).points for key in (other, loop)]
    session.command(
        "curve.point.update", curve=other, point=before[0][0].id, position=[2, 0.3, 0.1]
    )
    session.wait()
    for key in (other, loop):
        assert_seam(session.document.object(key))
    session.command("undo")
    assert [session.document.object(key).points for key in (other, loop)] == before


def assert_seam(item):
    assert item.result.status == "ready", item.result.error
    np.testing.assert_allclose(item.points[0].position, [0, 0.3, 0.1])
