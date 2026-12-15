"""A mirrored curve keeps its guide-layer bindings: one layer spans both sides (spec 8)."""

from anthroforge.core.mirroring import MirrorInstance
from tests.graph_fixtures import add_graph
from tests.test_fiber_creation import bind


def test_mirrored_curve_maps_guide_layer_bindings_to_the_same_layer(session, dense_box_guide):
    root = session.command("scp.empty", name="Skeleton")
    bone = add_graph(session, "box", parent=root)
    points = [dict(position=p) for p in [[-0.4, 0, 0.7], [0.4, 0, 0.7]]]
    curve = session.command("curve.create", points=points, owner=bone)
    session.wait()
    checkpoint = session.document.guiding_surface.active
    fiber = bind(session, bone, curve)
    session.command("mirror.configure", target=root, enabled=True, shift=2)
    session.wait()
    verify_mirror(session, root, fiber, checkpoint)


def verify_mirror(session, root, fiber, checkpoint):
    instance = MirrorInstance(fiber.id, root).id
    assert instance in session.document.mirrors.instances
    rows = session.command("mirror.attachment.inspect", target=instance)
    assert len(rows) == len(fiber.bindings) and {r["status"] for r in rows} == {"mapped"}
    assert {(r["mapped"]["target"], r["mapped"]["role"]) for r in rows} == {
        (checkpoint, "GUIDE_LAYER")
    }
