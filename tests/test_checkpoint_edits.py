"""Native guide edits must preserve the exact approved drawing domain."""
import numpy as np
import pytest

from anthroforge.core.guide_support import support
from tests.graph_fixtures import add_graph
from tests.test_guide_layer_lifecycle import point_tissue


@pytest.fixture
def pair(session, dense_box_guide):
    first = add_graph(session, "box")
    add_graph(session, "small_box", parent=first)
    session.command("guide.checkpoint.build", checkpoint=session.document.guiding_surface.layers[0].id)
    session.wait()
    return session.document.guiding_surface.layers


def test_rebuild_tail_preserves_legacy_prefix(session, pair):
    from dataclasses import replace

    guide = session.document.guiding_surface
    first = legacy_reference(session, pair[0])
    session.replace_document(guiding_surface=replace(guide, layers=(first, pair[1])))
    session.command("guide.checkpoint.build", checkpoint=pair[1].id)
    session.wait()
    rows = session.document.guiding_surface.layers
    assert rows[0].id == first.id and rows[0].stage.attachment == first.stage.attachment
    assert not rows[0].rigidrbf and rows[1].rigidrbf
    assert rows[1].id != pair[1].id


def legacy_reference(session, row):
    import json
    from dataclasses import replace

    from anthroforge.application import skin_assets

    asset = session.resources.skin[row.stage.attachment]
    info = json.loads(asset.metadata)
    info.pop("rigidrbf")
    legacy = skin_assets.create(dict(asset.arrays), info)
    session.resources.skin[legacy.digest] = legacy
    return replace(row, rigidrbf=False, stage=replace(row.stage, attachment=legacy.digest))


def test_intervening_tissue_requires_explicit_rebuild(session, pair):
    point = session.command("construction.point.create", guided=True, layer=pair[0].id,
                            position=[-.25, .1, 2])
    anchor = session.command("anchor.create", source=point)["object_id"]
    session.command("tissue.create", name="moving", source=anchor, layer=pair[0].id,
                    preset="CLOSED_BULK")
    session.wait()
    rows = session.command("guide.inspect")["checkpoints"]
    assert [r["current"] for r in rows] == [True, True, False]
    assert "Full rebuild" in rows[-1]["reason"]
    assert session.document.guiding_surface.layers[-1].stage == pair[-1].stage
    session.command("guide.checkpoint.build", checkpoint=pair[-1].id)
    session.wait()
    assert all(row["current"] for row in session.command("guide.inspect")["checkpoints"])


def test_move_across_skeletal_checkpoint(session, pair):
    key = point_tissue(session, "moving", pair[1].id, -.25)
    before = session.document.guiding_surface
    destination = before.layers[0].id
    session.command("guide.move.begin", target=key, checkpoint=destination)
    session.wait()
    session.command("guide.move.place")
    session.wait()
    review = session.command("guide.move.status")
    assert review["phase"] == "review", review
    assert session.document.guiding_surface == before
    verify_commit(session, key, review["destination"])
    session.command("undo")
    session.wait()
    assert session.document.guiding_surface == before


def verify_commit(session, key, destination):
    session.command("guide.move.commit")
    session.wait()
    guide = session.document.guiding_surface
    assert not guide.orphans
    assert support(session.document, session.document.object(key)) == destination
    assert guide.layers[guide.index(destination) + 1].predecessor == destination
    assert len(guide.layers) == 3
    rows = session.command("guide.inspect")["checkpoints"]
    assert [row["current"] for row in rows] == [True, True, False]
    assert "Full rebuild" in rows[-1]["reason"]


def test_repair_attached_polyline_without_retired_surface(session, dense_box_guide):
    add_graph(session, "box")
    base = session.document.guiding_surface.active
    key = point_tissue(session, "lower", base, -.25)
    top = session.document.guiding_surface.layers[-1].id
    session.command("guide.checkpoint.select", checkpoint=top)
    points = [[-.22, .13, .7], [0., .07, .8], [.20, .07, .8]]
    curve = session.command("curve.create", engine="POLYLINE",
                            points=[dict(position=p) for p in points])
    session.wait()
    session.command("construction.curve.attach", curve=curve)
    session.wait()
    session.command("object.delete", target=key)
    session.wait()
    repair_attached(session, base, curve)


def repair_attached(session, base, curve):
    result = session.command("guide.orphan.preview", targets=[curve], checkpoint=base)
    group, = result["groups"]
    assert not group["error"], group
    session.command("guide.orphan.commit", token=result["token"], approved=[group["id"]])
    session.wait()
    item = session.document.object(curve)
    assert not session.document.guiding_surface.orphans
    assert item.result.status == "ready" and item.edit is None
    assert [b.target for b in item.bindings] == [base, base]
    assert all(b.guide.layer == base for b in item.bindings)


def test_rigid_pose_transports_chain_and_keeps_selected_point(session, dense_box_guide):
    root = add_graph(session, "box")
    point_tissue(session, "lower", session.document.guiding_surface.active, -.25)
    point_tissue(session, "upper", session.document.guiding_surface.layers[-1].id, .3)
    top = session.document.guiding_surface.layers[-1].id
    session.command("guide.checkpoint.select", checkpoint=top)
    session.command("construction.point.create", guided=True, position=[-.21, -.07, 2.])
    session.wait()
    before = session.document.guiding_surface
    values = list(session.engine.decompose(session.document.entity(root).matrix))
    values[0] += .001
    session.command("scp.transform", entity=root, values=values)
    session.wait()
    verify_transport(session, before)


def verify_transport(session, before):
    after = session.document.guiding_surface
    assert not after.orphans and after.active == before.active
    assert [r.id for r in after.layers] == [r.id for r in before.layers]
    assert all(r["current"] for r in session.command("guide.inspect")["checkpoints"])
    for old, new in zip(before.layers, after.layers, strict=True):
        a = session.assets[old.stage.asset].mesh
        b = session.assets[new.stage.asset].mesh
        np.testing.assert_array_equal(a.array(3), b.array(3))
        np.testing.assert_allclose(a.array(0) + [.001, 0., 0.], b.array(0), rtol=0, atol=1e-11)
    verify_pose_history(session, before, after)


def verify_pose_history(session, before, after):
    session.command("undo")
    session.wait()
    assert session.document.guiding_surface == before
    session.command("redo")
    session.wait()
    assert session.document.guiding_surface == after
    lower = after.layers[1].sources[0].split("/")[0]
    session.command("tissue.inflation", target=lower, changes=dict(amount=.023))
    session.wait()
    changed = session.document.guiding_surface
    assert changed.layers[1].id != after.layers[1].id
    assert not changed.active and len(changed.orphans) == 2
