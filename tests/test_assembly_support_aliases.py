"""Explicit many-to-one mappings preserve set-like deformation support policies."""

from dataclasses import replace
from threading import Event
from types import SimpleNamespace

import pytest

from anthroforge.application import assembly_source, storage
from anthroforge.application.curve_copy import remapped_support_policy
from anthroforge.core.fiber_support_policy import FiberSupportPolicy
from anthroforge.core.surface_references import SurfaceReference
from tests.test_assembly_mapping import prepared
from tests.test_fiber_creation import bind, scene


def aliased_source(session, tmp_path):
    target, curve = scene(session)
    fiber = bind(session, target, curve)
    other = session.command("scp.duplicate", entity=target)
    session.wait()
    policy = dict(automatic=False, included=[dict(target=target), dict(target=other)])
    session.command("construction.curve.supports.configure", curve=fiber.id, policy=policy)
    session.wait()
    path = tmp_path / "aliased-supports.anthroforge"
    storage.atomic_save(path, session.document, session.resources)
    return target, other, fiber.id, assembly_source.inspect(str(path), Event())


def test_assembly_maps_two_explicit_supports_to_one_without_duplicates(session, tmp_path):
    target, other, fiber, source = aliased_source(session, tmp_path)
    choices = {key: dict(action="map", target=target, rebind=True) for key in (target, other)}
    value = prepared(session, source, [fiber], dict(mappings=choices))
    assert value.ready, value.findings
    copied = value.merge(session.document).object(value.identities[fiber])
    assert copied.support_policy == FiberSupportPolicy(False, (SurfaceReference(target),))
    assert {b.target for b in copied.bindings} == {target}
    assert all(b.attachment and b.attachment.binding for b in copied.bindings)


def test_support_remapping_retains_role_and_instance_distinctions():
    first = SurfaceReference("first")
    refs = (first, replace(first, target="second"), replace(first, instance="plane"))
    refs += (replace(first, role="TISSUE_FINAL"),)
    curve = SimpleNamespace(support_policy=FiberSupportPolicy(False, refs))
    result = remapped_support_policy(curve, {"first": "target", "second": "target"})
    assert result.included == tuple(replace(r, target="target") for r in (refs[0], *refs[2:]))


def test_support_remapping_still_rejects_include_exclude_conflicts():
    policy = FiberSupportPolicy(False, (SurfaceReference("first"),), (SurfaceReference("second"),))
    with pytest.raises(ValueError, match="included and excluded"):
        remapped_support_policy(SimpleNamespace(support_policy=policy), {"second": "first"})
