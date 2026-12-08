"""Patch density belongs to each authored SCP and each affected warm prefix."""

import pytest

from anthroforge.application import skin_avbd_identity, storage
from anthroforge.core.skin_avbd_settings import decode
from tests.graph_fixtures import graph_path
from tests.test_scp_skin_policy import capture_recipe, change


def global_density(session, value):
    session.command("guide.configure", values={"patch_remesh_density": value})


def inspected(session, owner):
    return session.command("skin.contributor.inspect", owner=owner)


def capture(session, path):
    rows = capture_recipe(session, path)["bones"]
    values = [row.get("patch_remesh_density", 1) for row in rows]
    prefixes, _ = skin_avbd_identity.prefixes(path, "same-runtime")
    return rows, values, prefixes


def test_density_applies_at_the_affected_pair_boundary(session, assembly, tmp_path):
    root, child = assembly
    session.command("import", path=str(graph_path("small_box")), parent=child, units=1)
    session.command("mirror.configure", target=root, enabled=True, shift=2)
    session.wait()
    global_density(session, 1.5)
    _, inherited, before = capture(session, tmp_path)
    change(session, child, patch_remesh_density=2.25)
    rows, overridden, after = capture(session, tmp_path)
    assert inherited == [1, 1.5, 1.5, 1.5, 1.5]
    assert overridden == [1, 2.25, 2.25, 1.5, 1.5]
    assert before[0] == after[0] and all(a != b for a, b in zip(before[1:], after[1:], strict=True))
    mirror = inspected(session, rows[2]["id"])
    assert not mirror["editable"] and mirror["effective"]["patch_remesh_density"] == 2.25


def test_reset_undo_and_project_roundtrip(session, assembly, tmp_path):
    _, child = assembly
    global_density(session, 2)
    change(session, child, patch_remesh_density=0.75)
    global_density(session, 1.5)
    assert inspected(session, child)["effective"]["patch_remesh_density"] == 0.75
    change(session, child, patch_remesh_density=None)
    inherited = inspected(session, child)
    assert inherited["settings"]["patch_remesh_density"] is None
    assert inherited["effective"]["patch_remesh_density"] == 1.5
    session.command("undo")
    config = saved_config(session, tmp_path / "density.anthroforge")
    assert config.patch_remesh_density == 1.5 and config.contributors[-1].patch_remesh_density == 0.75


def saved_config(session, path):
    session.command("save", path=str(path), blocked_policy="wait")
    saved, _ = storage.read_package(path, session.engine)
    return decode(saved.guiding_surface.draft_settings.configuration("AVBD"))


@pytest.mark.parametrize("bad", [0, -1, float("inf"), float("nan"), True])
def test_invalid_density_leaves_both_scopes_untouched(session, bad):
    owner = session.command("scp.empty", name="Source")
    before = session.document
    with pytest.raises(ValueError):
        global_density(session, bad)
    with pytest.raises(ValueError):
        change(session, owner, patch_remesh_density=bad)
    assert session.document == before
