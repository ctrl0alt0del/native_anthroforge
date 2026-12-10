"""The workbench hook tools, headless (specification_052 §6, Q32, Q44, Q45): the bottom-bar tool
offers the selection's hookable elements, makes a new hook or links an existing one, and the
inspectors list the hooks bound to an object and the hook's own bindings."""

import pytest
from PySide6.QtCore import QCoreApplication

from anthroforge.application import hook_queries, workspace_policy
from anthroforge.desktop import browser_tree
from anthroforge.desktop.controller import Controller
from tests.conftest import wait_for_geometry
from tests.graph_fixtures import graph_path


@pytest.fixture
def controller():
    app = QCoreApplication.instance() or QCoreApplication([])
    controller = Controller()
    controller.timer.stop()
    yield controller
    controller.close()
    assert app


def bone(controller):
    session = controller.session
    entity = session.command("import", path=str(graph_path("capsule")))["entity_id"]
    wait_for_geometry(session, entity)
    session.wait()
    return entity


def select(controller, key):
    controller.selection = key
    controller.hook_tools.synchronize()


def keys(controller, entity):
    return [k.text() for k in controller.session.document.entity(entity).construction.keys]


def test_a_bone_offers_every_control_and_a_picked_control_alone(controller):
    entity, tools = bone(controller), controller.hook_tools
    select(controller, entity)
    assert [e["part"] for e in tools.elements] == keys(controller, entity)
    controller.graph_display.selected = (entity, keys(controller, entity)[0])
    tools.synchronize()
    assert tools.elements == [dict(kind="GRAPH", target=entity, part=keys(controller, entity)[0])]


def test_a_hook_on_a_bone_sits_under_the_bone_in_the_tree_and_its_focus(controller):
    entity, tools = bone(controller), controller.hook_tools
    select(controller, entity)
    tools.create("Wrist")
    document = controller.session.document
    assert browser_tree.owners(document, controller.selection) == [entity]
    assert workspace_policy.associations(document, controller.selection) == {entity}


def test_new_hook_binds_the_selection_and_is_selected_with_its_bindings(controller):
    entity, tools = bone(controller), controller.hook_tools
    select(controller, entity)
    tools.create("Wrist")
    hook = controller.selection
    assert controller.session.document.control(hook).name == "Wrist"
    tools.synchronize()
    assert [row["part"] for row in tools.hookElements] == keys(controller, entity)
    assert all(row["weight"] == 1.0 for row in tools.hookElements)
    select(controller, entity)
    assert [row["name"] for row in tools.bound] == ["Wrist"]


def test_linking_an_existing_hook_adds_the_selection_to_it(controller):
    entity, tools = bone(controller), controller.hook_tools
    select(controller, entity)
    tools.create("Hook")
    hook = controller.selection
    point = controller.session.command("construction.point.create", position=[0.0, 0.0, 2.0])
    select(controller, point)
    assert tools.elements == [dict(kind="POINT", target=point, part="")]
    assert tools.hooks == [dict(id=hook, name="Hook", linked=False)]
    tools.link(hook)
    tools.synchronize()
    assert tools.hooks == [dict(id=hook, name="Hook", linked=True)]
    assert [row["owner"] for row in tools.bound[0]["elements"]] == [
        controller.session.document.object(point).name
    ]


def test_an_object_that_cannot_be_hooked_offers_nothing(controller):
    entity = bone(controller)
    session = controller.session
    group = session.command("scp.empty", name="Group", parent=entity)
    session.wait()
    select(controller, group)
    assert controller.hook_tools.elements == []


def bezier(session):
    """A two-point Bezier curve, and its second point's id."""
    points = [dict(position=p) for p in ((0, 0, 0), (1, 0, 0))]
    curve = session.command("curve.create", points=points, engine="BEZIER")
    session.wait()
    return curve, session.document.object(curve).points[1].id


def test_picked_curve_points_and_handles_become_curve_elements(controller):
    session = controller.session
    curve, second = bezier(session)
    picked = [
        dict(owner=curve, point=second, part="left"),
        dict(owner=curve, point=second, part="position"),
    ]
    elements = hook_queries.selection_elements(session.document, curve, None, picked)
    assert [e.part for e in elements] == [f"{second}:left", f"{second}:point"]
    assert [hook_queries.label(session.document, e) for e in elements] == [
        "Point 2 left handle",
        "Point 2",
    ]


def test_hook_overview_names_the_objects_it_moves(controller):
    entity = bone(controller)
    element = dict(kind="GRAPH", target=entity, part=keys(controller, entity)[0])
    hook = controller.session.command("hook.create", elements=[element])
    controller.selection = hook
    controller.refresh()
    name = controller.session.document.entity(entity).name
    assert controller.authoring.state["moves"] == [dict(id=entity, name=name)]
