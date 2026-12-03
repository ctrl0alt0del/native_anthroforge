"""Imported retained paths keep their own capture resources through checkpointing."""

from anthroforge.application import assembly_candidate, projects, storage
from tests.test_assembly_mapping import captured, prepared


def imported_fiber(session, tmp_path):
    target, fiber, source = captured(session, tmp_path)
    options = dict(mappings={target: dict(action="map", target=target, rebind=True)})
    candidate = prepared(session, source, [fiber.id], options)
    assert candidate.ready, candidate.findings
    assembly_candidate.install(session, candidate)
    session.wait()
    return candidate.identities[fiber.id]


def test_same_support_import_reopens_with_editable_retained_path(session, tmp_path):
    key = imported_fiber(session, tmp_path)
    path = tmp_path / "imported.anthroforge"
    storage.atomic_save(path, session.document, session.resources)
    projects.adopt(session, *storage.read_package(path, session.engine))
    fiber = session.document.object(key)
    point = fiber.points[1]
    position = [point.position[0], point.position[1], point.position[2] + 0.1]
    session.command("curve.point.update", curve=key, point=point.id, position=position)
    session.wait()
    updated = session.document.object(key)
    assert updated.result.status == "ready", updated.result.error
    assert updated.edit is None
    assert updated.points[1].position[2] > point.position[2] + 0.09
