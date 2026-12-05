"""Source construction and VCP creation preserve identity and use explicit guide-bound inputs."""

import pytest

from tests.test_fiber_creation import scene
from tests.test_skin_jobs import mock_builder
from tests.test_tissue_workflow import footprint, guided_bone


@pytest.fixture(autouse=True)
def bounded_enclosure(monkeypatch):
    mock_builder(monkeypatch)


def created(session, operation, **arguments):
    result = session.command(operation, **arguments)
    target = result["object_id"] if isinstance(result, dict) else result
    job = session.scheduler.registry.by_id.get(target)
    if job:
        target = next(iter(job.outputs))
    session.wait()
    failures = [
        j.error for j in session.scheduler.jobs if target in j.outputs and j.state == "failed"
    ]
    assert not failures, failures
    return session.document.object(target)


def surface_scene(session):
    target, first = scene(session)
    second = session.command(
        "curve.create",
        points=[dict(position=p) for p in [[-0.4, 0.3, 0.7], [0, 0.5, 0.8], [0.4, 0.3, 0.7]]],
    )
    session.wait()
    surface = created(session, "surface.create", curves=[first, second])
    return target, surface, (first, second)


def test_anchor_creation_and_vcp_undo_retain_the_guided_point(session):
    guided_bone(session)
    key = session.command("construction.point.create", position=[0, 0, .7], guided=True)
    point = session.document.object(key)
    anchor = created(session, "anchor.create", source=key)
    tissue = created(session, "tissue.create", source=anchor.id)
    assert tissue.source == anchor.id and anchor.source == point.id and tissue.final_result.asset
    session.command("undo")
    assert session.document.object(key) == point and tissue.id not in session.document.registry.records
    session.command("redo")
    session.wait()
    assert session.document.object(tissue.id).source == anchor.id


@pytest.mark.parametrize("closed", [False, True])
def test_raw_curve_cannot_supply_a_vcp_or_become_a_fiber_implicitly(session, closed):
    _, source = scene(session, closed)
    before = session.document
    with pytest.raises(ValueError, match="Anchor, Fiber or Membrane"):
        session.command("tissue.create", source=source)
    with pytest.raises(ValueError, match="geodesic Curve"):
        session.command("fiber.create", curve=source)
    assert session.document == before


def test_ordinary_surface_cannot_supply_a_vcp_or_a_membrane(session):
    _, source, curves = surface_scene(session)
    before, cursor = session.document, session.history.cursor
    with pytest.raises(ValueError, match="Anchor, Fiber or Membrane"):
        session.command("tissue.create", source=source.id)
    with pytest.raises(ValueError, match="must be Fibers"):
        session.command("membrane.create", fibers=curves)
    assert session.document == before and session.history.cursor == cursor


def test_anatomically_attached_curve_keeps_consumers_and_cannot_supply_a_vcp(session):
    target, original, curves = surface_scene(session)
    attached = created(session, "construction.curve.attach", curve=curves[0])
    assert attached.id == curves[0] and attached.bindings[0].target == target
    assert [u.curve for u in session.document.object(original.id).curves] == list(curves)
    with pytest.raises(ValueError, match="Anchor, Fiber or Membrane"):
        session.command("tissue.create", source=attached.id)


def test_nonguided_point_needs_a_guide_before_creating_an_anchor(session):
    source = session.command("construction.point.create", position=[0, 0, .7])
    before, cursor = session.document, session.history.cursor
    with pytest.raises(ValueError, match="guided Point"):
        session.command("anchor.create", source=source)
    assert session.document == before and session.history.cursor == cursor


def test_ordinary_point_attachment_uses_same_nearest_default(session):
    target, _ = scene(session)
    source = session.command("construction.point.create", position=[0, 0, 0.7])
    anchor = created(session, "construction.point.attach", source=source)
    assert anchor.binding.reference.target == target


@pytest.mark.parametrize("role", ["TISSUE_BASE", "TISSUE_FINAL", "UNKNOWN"])
def test_ordinary_point_attachment_does_not_substitute_a_requested_surface_role(session, role):
    scene(session)
    source = session.command("construction.point.create", position=[0, 0, 0.7])
    before, cursor = session.document, session.history.cursor
    with pytest.raises(ValueError, match="explicit parent"):
        session.command("construction.point.attach", source=source, role=role)
    assert session.document == before and session.history.cursor == cursor


def test_converted_surface_roundtrips_without_recomputation(session, tmp_path):
    guided_bone(session)
    source = footprint(session)
    tissue = created(session, "tissue.create", source=source)
    before = session.document.objects
    location = tmp_path / "automatic.anthroforge"
    session.command("save", path=str(location), blocked_policy="wait")
    session.wait()
    session.command("open", path=str(location))
    session.wait()
    assert session.document.objects == before
    assert session.document.object(tissue.id).result.asset in session.assets
