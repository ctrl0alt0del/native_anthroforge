"""Replace source on a graph SCP (Codex review, 2026-12-09): the review compares the bone's
evaluated surface, which dependents are bound to, and the hooks move to the new graph before
the candidate is evaluated and when it is installed."""

from tests.graph_fixtures import add_graph, graph_path


def assessed(session, target, name):
    result = session.command("scp.mesh.replace.assess", target=target, path=str(graph_path(name)))
    session.wait(10)
    return result, session.command("scp.mesh.replace.status")


def test_a_reshaped_bone_is_compared_by_its_evaluated_surface(session):
    target = add_graph(session, "capsule")
    faces = session.document.entity(target).construction.faces
    session.command("graph.update", entity=target, faces=faces + 400)
    session.wait(10)
    _, state = assessed(session, target, "capsule")
    assert state["state"] == "ready" and not state["matching_topology"], state


def test_replace_source_moves_hooks_to_the_new_graph(session):
    target = add_graph(session, "branched")
    last = session.document.entity(target).construction.keys[-1].text()
    hook = session.command("hook.create", elements=[dict(kind="GRAPH", target=target, part=last)])
    session.wait(10)
    result, state = assessed(session, target, "capsule")
    assert state["state"] == "ready", state.get("error")
    session.command("scp.mesh.replace.apply", token=result["token"])
    session.wait(10)
    item = session.document.entity(target)
    keys = {key.text() for key in item.construction.keys}
    parts = [b.element.part for b in session.document.control(hook).bindings]
    assert parts and set(parts) <= keys and item.result.status == "ready", (parts, keys)
