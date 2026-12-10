"""Qualified volume sampling reports its limits and leaves authored geometry untouched."""

import numpy as np
import pytest

from anthroforge.core.entities import IDENTITY
from anthroforge.native import inspection_volume
from anthroforge.native.mesh import NativeCancellation
from tests.conftest import CUBE
from tests.graph_fixtures import add_graph
from tests.test_surface_query_modes import compound


def scaled(value):
    matrix = np.array(IDENTITY).reshape(4, 4)
    matrix[:3, :3] *= value
    return matrix.ravel()


def test_inside_boundary_outside_and_mirror(session):
    mesh = session.engine.import_mesh(CUBE, 1, False)
    inside = inspection_volume.inspect(mesh, scaled(0.5), mesh, IDENTITY, 0)
    assert inside["available"] and inside["inside"] == 8 and inside["outside"] == 0
    assert inside["maximum_inside_distance"] == pytest.approx(0.25)
    assert len(inside["lines"]) == 2
    boundary = inspection_volume.inspect(mesh, IDENTITY, mesh, IDENTITY, 0)
    assert boundary["boundary"] == 8 and boundary["inside"] == 0
    mirror = inspection_volume.inspect(mesh, scaled(2), mesh, scaled([-1, 1, 1]), 0)
    assert mirror["available"] and mirror["outside"] == 8


def crossing(engine, tmp_path):
    """Two triangles that cross each other and enclose no volume."""
    path = tmp_path / "crossing.obj"
    path.write_text(
        "v -1 -1 0\nv 1 -1 0\nv 0 1 0\nv 0 -.5 -1\nv 0 -.5 1\nv .5 .5 0\nf 1 2 3\nf 4 5 6\n"
    )
    return engine.import_mesh(path, 1, False)


def test_ambiguous_volumes_and_cancellation_are_explicit(session, tmp_path):
    mesh = session.engine.import_mesh(CUBE, 1, False)
    open_mesh = crossing(session.engine, tmp_path)
    result = inspection_volume.inspect(mesh, IDENTITY, open_mesh, IDENTITY, 0)
    assert not result["available"] and result["reason"]
    nested = inspection_volume.inspect(mesh, IDENTITY, compound(session.engine), IDENTITY, 0)
    assert not nested["available"] and nested["reason"] == "Nested interior shells"
    cancel = NativeCancellation(session.engine)
    cancel.set()
    with pytest.raises(ValueError, match="[Cc]ancel"):
        inspection_volume.inspect(mesh, IDENTITY, mesh, IDENTITY, cancel.handle)


def test_volume_query_is_explicit_read_only_and_revision_qualified(session):
    first = add_graph(session, "box")
    second = add_graph(session, "small_box", parent=first)
    before, cursor = session.document, session.history.cursor
    session.command("geometry.volume", target=first, other=second)
    session.wait()
    result = session.command("geometry.volume.status")
    assert result["state"] == "ready", result
    # The small box lies inside the box, so every sample of the box lies outside it.
    assert result["report"]["outside"] == result["report"]["sampled"] > 0
    assert session.document is before and session.history.cursor == cursor
    session.command("scp.delete", entity=second)
    assert session.command("geometry.volume.status")["state"] == "stale"
