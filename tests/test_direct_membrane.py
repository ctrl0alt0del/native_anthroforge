"""Direct authoring against a deliberately coarse guiding surface."""

import numpy as np
import pytest

from anthroforge.application import storage
from anthroforge.native import triangle_material
from tests.graph_fixtures import add_graph
from tests.test_guide_layer_lifecycle import confirm, point_tissue
from tests.test_tissue_parts_workflow import branch_rails


def guide(session, density=802):
    session.command("skin.configure", section="draft_settings", values=dict(root_vertices=density))
    add_graph(session, "box")
    session.wait()
    return session.document.guiding_surface.drawing.stage


def outline():
    root, top, a, b = branch_rails()
    boundary = [root[0], a[0], *a[1:], *reversed(b), root[-1], top[-1], top[0]]
    return [[x, y, .5] for x, y in boundary]


def draw(session, density=802):
    guide(session, density)
    return session.command("membrane.create", loops=[outline()], interior=[.01, .1, .5])


def test_coarse_patch(session, tmp_path):
    target = draw(session)
    item = session.document.object(target)
    mesh = session.assets[item.result.asset].mesh
    assert len(session.document.objects) == 1 and not item.inputs
    assert len(triangle_material.arrays(mesh)[0]) == mesh.counts[3]+1
    x, y, _ = mesh.array(0).T
    assert np.sum((x < -.22) & (y > .02) & (y < .23)) > 5
    assert np.sum((x > .22) & (y > .02) & (y < .23)) > 5
    assert np.sum((abs(x) < .08) & (y < -.2)) > 5
    path = tmp_path / "direct.anthroforgex"
    session.command("save", path=str(path), blocked_policy="wait")
    doc, _ = storage.read_package(path, session.engine)
    assert doc.object(target).loops == item.loops


def test_painted_patch(session):
    stage = guide(session)
    points = outline()
    token = session.command("guide.paint.preview", segments=[points+[points[0]]],
                            interior=[.01, .1, .5], revision=stage.revision)
    session.wait()
    status = session.command("guide.paint.status")
    assert status["ready"], status["error"]
    target = session.command("guide.paint.commit", token=token)
    session.wait()
    item = session.document.object(target)
    assert len(session.document.objects) == 2
    assert item.final_result.asset, (item.base_result.error, item.rest_result.error, item.intrinsic_result.error)


def test_edit_restore(session):
    key = draw(session)
    before = session.document.object(key)
    row = before.loops[0]
    assert session.command("membrane.inspect", target=key, spacing_mm=0)["loops"][0][0]["handle"]
    session.command("membrane.boundary", target=key, action="move", point=row[3].id,
                    position=[-.18, -.39, .5], radius_mm=220)
    session.wait()
    after = session.document.object(key)
    assert after.result.status == "ready", after.result.error
    assert after.loops[0][3].id == row[3].id and after.loops[0][2] != row[2]
    assert after.loops[0][4] == row[4]
    session.command("undo")
    assert session.document.object(key).loops == before.loops


def arrows(session, target):
    points = [[0., -.26, .55], [0., .11, .55], [-.29, .12, .55], [.29, .12, .55]]
    session.command("membrane.direction", target=target, action="draw", positions=points, parents=[-1,0,1,1])
    session.wait()
    return session.document.object(target).arrows[0]


def test_directions(session):
    key = draw(session)
    arrow = arrows(session, key)
    session.command("membrane.direction", target=key, action="reverse", arrow=arrow.id)
    session.wait()
    assert session.document.object(key).arrows[0].reversed
    with pytest.raises(ValueError, match="cross"):
        session.command("membrane.direction", target=key, action="draw",
                        positions=[[-.12, -.1, .55], [.12, -.1, .55]])


@pytest.mark.parametrize('density', [802, 1602])
def test_proposal(session, density):
    key = draw(session, density)
    token = session.command("membrane.mcs.preview", target=key)
    session.wait()
    status = session.command("membrane.mcs.status")
    assert status["ready"], status["error"]
    graph = status["graph"]
    pts = np.asarray(graph["positions"])[graph["terminals"]]
    assert len(pts) == 3
    assert pts[:, 0].min() < -.2 and pts[:, 0].max() > .2 and pts[:, 1].min() < -.2
    session.command("membrane.mcs.accept", token=token, root=graph["terminals"][0])
    session.wait()
    assert session.document.object(key).arrows[0].provider == "MCS"


def thickness(session, target):
    session.wait()
    item = session.document.object(target)
    assert item.rest_result.status == "ready", (item.base_result.error, item.rest_result.error)
    assert item.final_result.status == "ready", (item.intrinsic_result.error, item.final_result.error)
    xyz = session.assets[item.base_result.asset].mesh.array(0)
    shell = session.assets[item.rest_result.asset].mesh.array(0)
    return np.linalg.norm(shell.reshape(2, -1, 3)-xyz, axis=2)*1000


def test_thickness(session):
    key = draw(session)
    tissue = session.command("tissue.create", source=key)
    initial = thickness(session, tissue)[0]
    index = int(initial.argmax())
    assert initial[index] == pytest.approx(20)
    session.command("tissue.thickness", target=tissue, amount_mm=5, indices=[index])
    assert thickness(session, tissue)[0, index] == pytest.approx(25)
    session.command("tissue.inflation", target=tissue, changes=dict(amount=.04))
    assert thickness(session, tissue)[0, index] == pytest.approx(45)
    session.command("tissue.configure", target=tissue, changes=dict(both_sides=True))
    assert thickness(session, tissue)[1, index] == pytest.approx(20)
    session.command("tissue.thickness", target=tissue, erase=True, indices=[index])
    assert thickness(session, tissue)[0, index] == pytest.approx(40)


def test_longitudinal(session):
    key = draw(session)
    arrows(session, key)
    tissue = session.command("tissue.create", source=key)
    session.wait()
    session.command("tissue.inflation", target=tissue, changes=dict(mode="LONGITUDINAL"))
    assert thickness(session, tissue).max() > 10


def test_unequal_arms():
    from anthroforge.application.membrane_directions import progress

    args = ([-1, 0, 1, 2, 1, 4], [40, 30, 30, 10, 10])
    np.testing.assert_allclose(progress(*args), [0, .4, .7, 1, .7, 1])
    np.testing.assert_allclose(progress(*args, reverse=True), [1, .6, .3, 0, .3, 0])


def test_brush(session):
    key = draw(session)
    row = session.document.object(key).loops[0]
    session.command("membrane.boundary", target=key, action="add", positions=[[0, -.32, .54]], radius_mm=70)
    session.wait()
    result = session.document.object(key)
    assert result.result.status == "ready", result.result.error
    assert set(p.id for p in row) <= set(p.id for p in result.loops[0])
    assert min(p.hit.position[1] for p in result.loops[0]) < -.33


def test_clearance_and_flow(session):
    from anthroforge.application import membrane_flow
    from anthroforge.core.entities import IDENTITY

    key = draw(session)
    arrows(session, key)
    session.command("membrane.boundary", target=key, action="clearance", clearance_mm=5)
    session.wait()
    target = session.command("tissue.create", source=key)
    thickness(session, target)
    item = session.document.object(target)
    base = session.assets[item.base_result.asset].mesh
    shell = session.assets[item.rest_result.asset].mesh
    result = membrane_flow.capture(session.document, session.resources, item, base, shell, IDENTITY, 0)
    assert len(result.offsets) == 4 and len(result.samples) >= 3


def test_repair(session, tmp_path):
    key = draw(session)
    arrow = arrows(session, key)
    hole = [[x,y,.55] for x,y in [(-.04,-.10), (.04,-.1), (.04,-.03), (-.04,-.03)]]
    session.command("membrane.boundary", target=key, action="hole", positions=hole)
    session.wait()
    assert session.document.object(key).arrows[0].broken
    path = tmp_path / "repair.anthroforgex"
    session.command("save", path=str(path), blocked_policy="wait")
    doc, _ = storage.read_package(path, session.engine)
    assert doc.object(key).arrows[0].broken
    session.command("membrane.boundary", target=key, action="remove_hole", loop=1)
    assert session.document.object(key).arrows == (arrow,)


@pytest.mark.parametrize("operation,args", [
    ("surface.create", {"curves": ["rail"]}),
    ("surface.preview", {"curves": ["rail"]}),
    ("membrane.create", {"fibers": ["rail"]}),
    ("tissue.create", {"fibers": ["rail"]}),
    ("muscle.paint.new", {}),
    ("muscle.paint.generate", {}),
    ("muscle.paint.update", {}),
])
def test_retired_paths_write_nothing(session, operation, args):
    before = session.document
    with pytest.raises(ValueError):
        session.command(operation, **args)
    assert session.document == before and not session.document.objects


def test_supported_scene_rules():
    from anthroforge.application.vcp_format import GUIDED, require

    require({"objects": [{"kind": "surface"}, {"kind": "guide_fiber"}]})
    current = dict(kind=GUIDED)
    for kind in ("layered_vcp_2", "layered_vcp_999"):
        snapshot = dict(objects=[current, dict(kind=kind, state={"name":"left arm"})])
        scene = dict(objects=[current], reconstruction=dict(snapshots=[dict(scene=snapshot, id="copy")]))
        with pytest.raises(ValueError, match="copy.*left arm"):
            require(scene)


def test_signed_minimum(session, tmp_path):
    key = draw(session)
    tissue = session.command("tissue.create", source=key)
    i = int(thickness(session, tissue)[0].argmax())
    session.command("tissue.inflation", target=tissue, changes=dict(amount=.005, minimum=.002))
    session.wait()
    session.command("tissue.thickness", target=tissue, indices=[i], amount_mm=-10)
    assert thickness(session, tissue)[0, i] == pytest.approx(2)
    session.command("tissue.inflation", target=tissue, changes=dict(amount=.025))
    assert thickness(session, tissue)[0, i] == pytest.approx(15)
    path = tmp_path / "only-current.anthroforgex"
    session.command("save", path=str(path), blocked_policy="wait")
    doc, _ = storage.read_package(path, session.engine)
    assert doc.object(tissue).parts == session.document.object(tissue).parts


def test_external_review(session):
    key = draw(session)
    arrow = arrows(session, key)
    graph = dict(positions=[h.position for h in arrow.hits], edges=[[0,1],[1,2],[1,3],[2,3]])
    token = session.command("membrane.mcs.preview", target=key, graph=graph)
    session.wait()
    with pytest.raises(ValueError, match="loop"):
        session.command("membrane.mcs.accept", token=token, root=0)
    assert session.document.object(key).arrows == (arrow,)
    graph["edges"].pop()
    session.command("membrane.mcs.accept", token=token, graph=graph, root=0)
    assert session.document.object(key).arrows[0].provider == "External MCS"


def test_shared(session):
    key = draw(session)
    first = session.command("tissue.create", source=key)
    session.wait()
    second = session.command("tissue.create", source=key)
    session.wait()
    assets = [session.document.object(k).base_result.asset for k in (first, second)]
    session.command("membrane.boundary", target=key, action="clearance", clearance_mm=3)
    session.wait()
    for target, asset in zip((first, second), assets, strict=True):
        item = session.document.object(target)
        assert item.base_result.asset != asset and item.base_result.status == "ready", item.base_result.error


def test_cancellation(session):
    key = draw(session)
    original = arrows(session, key)
    token = session.command("membrane.mcs.preview", target=key)
    session.command("membrane.mcs.cancel")
    session.wait()
    with pytest.raises(ValueError):
        session.command("membrane.mcs.accept", token=token, root=0)
    assert session.document.object(key).arrows == (original,)


def test_branch_from_shaft(session):
    key = draw(session)
    pts = [[-.26, .12, .55], [.27, .12, .55]]
    session.command("membrane.direction", target=key, action="draw", positions=pts)
    session.wait()
    before = session.document.object(key).arrows[0]
    session.command("membrane.direction", target=key, action="branch", arrow=before.id, node=1,
                    shaft=True, positions=[[.01,.12,.55], [0,-.22,.55]])
    session.wait()
    assert session.document.object(key).arrows[0].parents == (-1,0,1,1)
    session.command("undo")
    assert session.document.object(key).arrows == (before,)


def test_repeated_brush(session):
    key = draw(session)
    original = session.document.object(key).loops[0]
    for action in ["add", "erase"]*2:
        session.command("membrane.boundary", target=key, action=action, positions=[[.02, -.33, .54]], radius_mm=60)
        session.wait()
    result = session.document.object(key).loops[0]
    assert len(result) < 55 and original[0] in result
    assert all(p.id in {v.id for v in result} for p in original)


def test_unavailable_longitudinal(session):
    key = draw(session)
    target = session.command("tissue.create", source=key)
    session.wait()
    with pytest.raises(ValueError, match="directions"):
        session.command("tissue.inflation", target=target, changes=dict(mode="LONGITUDINAL"))


def test_broken_link(session):
    key = draw(session)
    arrows(session, key)
    target = session.command("tissue.create", source=key)
    session.wait()
    session.command("tissue.inflation", target=target, changes=dict(mode="LONGITUDINAL"))
    thickness(session, target)
    previous = session.document.object(target).final_result.asset
    hole = [[x,y,.55] for x,y in [(-.04,-.10), (.04,-.1), (.04,-.03), (-.04,-.03)]]
    session.command("membrane.boundary", target=key, action="hole", positions=hole)
    session.wait()
    current = session.document.object(target)
    assert current.final_result.asset == previous and current.rest_result.status != "ready"


def test_move_painted_membrane(session):
    guide(session)
    start = session.document.guiding_surface.active
    point_tissue(session, "Lower", start, -.25)
    layer = session.document.guiding_surface.layers[-1].id
    key = session.command("membrane.create", loops=[outline()], interior=[.01,.1,.5], checkpoint=layer)
    tissue = session.command("tissue.create", source=key)
    i = int(thickness(session, tissue)[0].argmax())
    session.command("tissue.thickness", target=tissue, indices=[i], amount_mm=4, radius_mm=30)
    session.wait()
    session.command("guide.move.begin", target=tissue, checkpoint=start)
    session.wait()
    confirm(session, tissue, start)
    assert session.document.object(tissue).parts[0].a.corrections[0].hit.layer == start


def test_stale_review(session):
    key = draw(session)
    original = arrows(session, key)
    graph = dict(positions=[h.position for h in original.hits], edges=[[0,1], [1,2], [1,3]])
    token = session.command("membrane.mcs.preview", target=key, graph=graph)
    session.wait()
    session.command("membrane.mcs.review", token=token, action="cut", index=2, root=0)
    assert len(session.command("membrane.mcs.status")["graph"]["terminals"]) == 2
    session.command("membrane.mcs.review", token=token, action="restore")
    assert len(session.command("membrane.mcs.status")["graph"]["terminals"]) == 3
    session.command("membrane.direction", action="reverse", target=key, arrow=original.id)
    with pytest.raises(ValueError, match="current"):
        session.command("membrane.mcs.accept", token=token, root=0)
    assert session.document.object(key).arrows[0].reversed


def test_separate_islands(session):
    guide(session)
    box = [[x,y,.55] for x,y in [(-.2,0), (-.1,0), (-.1,.1), (-.2,.1)]]
    other = [[-x,y,z] for x,y,z in box]
    with pytest.raises(ValueError):
        session.command("membrane.create", loops=[box, other], interior=[-.15,.05,.55])
    assert not session.document.objects


def test_mixed_outline(session):
    stage = guide(session)
    row = outline()
    top = np.linspace(row[-2], row[-1], 80).tolist()
    segments = [row[:5], row[4:9], top, [row[-1], row[0]]]
    token = session.command("guide.paint.preview", segments=segments, interior=[0,.1,.5], revision=stage.revision)
    session.wait()
    key = session.command("guide.paint.commit", token=token, membrane_only=True, name="Mixed")
    before = session.document.object(key)
    assert 10 <= len(before.loops[0]) < 40
    assert len([p for p in before.loops[0] if p.manual]) == 4
    for spacing in (0, 60, 500):
        session.command("membrane.inspect", target=key, spacing_mm=spacing)
    assert session.document.object(key) == before


def test_single_redraw_delete(session):
    key = draw(session)
    row = session.document.object(key).loops[0]
    session.command("membrane.boundary", target=key, action="move", point=row[3].id,
                    position=[-.18,-.36,.54], radius_mm=500, single=True)
    session.wait()
    assert session.document.object(key).loops[0][4] == row[4]
    session.command("membrane.boundary", target=key, action="redraw", point=row[3].id, end=row[4].id,
                    positions=[[0,-.41,.54]])
    session.wait()
    middle = session.document.object(key).loops[0][1]
    assert not middle.manual
    session.command("membrane.boundary", target=key, action="delete", point=middle.id)
    session.wait()
    assert {p.id for p in session.document.object(key).loops[0]} == {p.id for p in row}
