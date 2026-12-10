from dataclasses import replace

import pytest

from anthroforge.application import dependencies
from anthroforge.application.object_operations import straight_curve
from anthroforge.application.storage import decode_document, document_state
from anthroforge.core.construction import Control, Primitive
from anthroforge.core.document import Document
from anthroforge.core.entities import SCP
from anthroforge.core.hooks import ElementRef, HookBinding
from anthroforge.core.results import Port


def body_document():
    """An imported SCP with a curve parented to it."""
    body = SCP("Body", id="body", primitive=Primitive("GRAPH", source="mesh"))
    return Document(entities=(body,), objects=(replace(straight_curve(), parent="body"),))


def test_value_edits_share_structure_but_keep_snapshot_values_independent():
    before = body_document()
    item = before.entity("body")
    curve = before.objects[0]
    point = replace(curve.points[0], position=(0, 1, 0))
    changed = replace(curve, points=(point, *curve.points[1:]))
    after = replace(before, objects=(changed,))
    assert after.object(curve.id) == changed
    assert before.entity("body") is item
    assert after.index.structure is before.index.structure
    assert replace(after, revision=7).index is after.index
    with pytest.raises(TypeError):
        after.index.entities["body"] = item


def test_cached_validation_rejects_changed_global_identities_and_parent_links():
    document = body_document()
    item = document.entity("body")
    curve = document.objects[0]
    point = replace(curve.points[0], id=item.id)
    curve = replace(curve, points=(point, *curve.points[1:]))
    with pytest.raises(ValueError, match="unique"):
        replace(document, objects=(curve,))
    with pytest.raises(ValueError, match="tree"):
        replace(document, entities=(replace(item, parent="missing"),))


def hooked_document():
    """A hook that follows the body and moves the first point of the body's curve."""
    document = body_document()
    curve = document.objects[0]
    element = ElementRef("CURVE", curve.id, curve.points[0].id + ":point")
    control = Control("Hook", id="hook", follow="body", bindings=(HookBinding(element),))
    return replace(document, controls=(control,))


def test_graph_reuse_and_hook_follow_cycles():
    document = hooked_document()
    curve = document.objects[0].id
    graph = dependencies.graph(document)
    assert not dependencies.blocked(graph)
    assert graph[Port(curve, "path")] == {Port("hook", "control")}
    cyclic = replace(document, controls=(replace(document.control("hook"), follow="hook"),))
    assert Port("hook", "control") in dependencies.blocked(dependencies.graph(cyclic))
    assert dependencies.graph(document) is graph and not dependencies.blocked(graph)


def test_cached_validation_rejects_a_missing_follow_source():
    document = hooked_document()
    with pytest.raises(ValueError, match="source does not exist"):
        replace(document, controls=(replace(document.control("hook"), follow="missing"),))


def test_origin_following_and_global_freeze_update_dependency_edges():
    """An origin-following child reads only its parent's pose (surface reads left in 0.5.2)."""
    root = SCP("Root", id="root")
    child = SCP("Child", id="child", parent="root")
    document = Document(entities=(root, child))
    assert dependencies.graph(document)[Port("child", "pose")] == {Port("root", "pose")}
    frozen = replace(document, attachments_enabled=False)
    assert not dependencies.graph(frozen)[Port("child", "pose")]


def test_indexes_are_derived_and_do_not_enter_project_schema():
    document = hooked_document()
    data = document_state(document)
    assert "_index" not in data
    restored = decode_document(data)
    assert restored == document
    assert restored.index is not document.index
    assert dependencies.graph(restored) == dependencies.graph(document)
