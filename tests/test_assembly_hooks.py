"""Import Anatomy copies the hooks a selection needs once (spec 9, Q50)."""

from threading import Event

import pytest

from anthroforge.application import assembly_source, storage
from anthroforge.core.document import Document
from tests.test_assembly_mapping import prepared


def hooked_source(session, tmp_path):
    rows = ([[0, 0, 0], [1, 0, 0]], [[0, 1, 0], [1, 1, 0]])
    curves = [session.command("curve.create", points=[dict(position=p) for p in r]) for r in rows]
    session.wait()
    parts = [session.document.object(k).points[0].id + ":point" for k in curves]
    elements = [dict(kind="CURVE", target=k, part=p) for k, p in zip(curves, parts, strict=True)]
    session.command("hook.create", elements=elements)
    session.wait()
    path = tmp_path / "hooked.anthroforge"
    storage.atomic_save(path, session.document, session.resources)
    return curves, assembly_source.inspect(str(path), Event())


@pytest.mark.parametrize("count", [1, 2])
def test_a_shared_hook_is_copied_once_with_only_the_selected_bindings(session, tmp_path, count):
    curves, source = hooked_source(session, tmp_path)
    destination = Document()
    value = prepared(session, source, curves[:count], destination=destination)
    assert value.ready, value.findings
    merged = value.merge(destination)
    copied = {value.identities[k] for k in curves[:count]}
    (hook,) = merged.controls
    assert {b.element.target for b in hook.bindings} == copied
    points = {p.id for k in copied for p in merged.object(k).points}
    assert {b.element.part.split(":")[0] for b in hook.bindings} <= points
