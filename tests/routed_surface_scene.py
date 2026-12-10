"""Real API fibers, membranes and tissue goals for the sampling comparison."""

from anthroforge.core.surfaces import Surface
from tests.graph_fixtures import add_graph


def cube(session, parent, position):
    """A box graph SCP (half extents 1.25, 0.75, 0.5) at the position."""
    key = add_graph(session, "box", parent=parent)
    move(session, key, position)
    return key


def move(session, key, position):
    session.command("scp.transform", entity=key, values=[*position, 0, 0, 0, 1, 1, 1])
    session.wait()


def fiber(session, parents, y):
    key = session.command(
        "curve.create",
        engine="ROUTED",
        settings=dict(samples=3),
        points=[dict(position=[x, y, 0.25]) for x in (-1.499999, 1.499999)],
    )
    session.wait()
    return bind(session, parents, key)


def bind(session, parents, key):
    bindings = [
        dict(point=p.id, target=t)
        for p, t in zip(session.document.object(key).points, parents, strict=True)
    ]
    session.command("construction.curve.attach", curve=key, bindings=bindings)
    session.wait()
    return key


def surface(session, fibers, exact):
    session.command("surface.create", curves=fibers, strips=2, exact=exact)
    session.wait()
    return next(o.id for o in reversed(session.document.objects) if isinstance(o, Surface))


def static_tissue(session):
    """A tissue on a membrane of two straight polylines, independent of the routed supports."""
    rows = []
    for y in (-0.1, 0.1):
        points = [dict(position=[x, y, 0.3]) for x in (-0.9, -0.3)]
        rows.append(session.command("curve.create", engine="POLYLINE", points=points))
    session.wait()
    key = session.command("tissue.create", source=surface(session, rows, False), preset="CUSTOM")
    session.wait()
    return key


def goal(session, child, target, role):
    """A region goal of the child tissue, bound to the target tissue's Base or Final surface."""
    from tests.test_tissue_target_regions import bind_region

    region = session.command("tissue.constraint.add", target=child, mask="ALL")
    session.wait()
    return bind_region(session, child, region, target, role)


def create(session):
    # The box graph reaches 1.258 in x, so the inner faces lie just outside x = -1.5 and 1.5,
    # where the fibers end.
    left = cube(session, "", [-2.76, 0, 0])
    right, obstacle = cube(session, left, [2.76, 0, 0]), cube(session, left, [0, 0, 3])
    fibers = [fiber(session, [left, right], y) for y in (-0.2, 0.2)]
    exact, uniform = [surface(session, fibers, mode) for mode in (True, False)]
    tissue = session.command("tissue.create", source=uniform, preset="CUSTOM")
    session.wait()
    supports = [left, right, obstacle]
    return dict(supports=supports, fibers=fibers, exact=exact, uniform=uniform, tissue=tissue)
