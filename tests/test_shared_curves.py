"""Observable source sharing, placement, reference safety and transaction contracts."""


def vertices(session, entity):
    return session.assets[session.document.entity(entity).result.asset].mesh.array(0).copy()


def move(session, target, x, operation="object.transform"):
    key = "entity" if operation == "scp.transform" else "target"
    session.command(operation, **{key: target}, values=[x, 0, 0, 0, 0, 0, 1, 1, 1])
    session.wait(5)


def test_curve_creation_has_no_anatomical_wrapper_and_one_undo(session):
    before = session.history.cursor
    curve = session.command("curve.create", name="Guide")
    assert not session.document.entities
    assert session.document.object(curve).name == "Guide"
    assert session.history.cursor == before + 1
    session.command("undo")
    assert not session.document.objects
    session.command("redo")
    assert session.document.object(curve).name == "Guide"
