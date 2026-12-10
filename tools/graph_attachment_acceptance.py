"""Graph attachment acceptance on real bones (specification_052 §11).

The sacrum, L5–L1 and the right hip are built in the SCP graph editor and brought in as in
graph_scp_document_acceptance. Then, in the running workbench:
1-2. every child joins its parent at the closest control pair;
3. a sacrum control is dragged with the viewport gizmo and every joint stays seated; the drag
   is timed to the next rendered frame (§4.2, under 50 ms);
4. the L4 control at the L3 joint is scaled ×1.3 with the gizmo: the L4–L3 spacing changes;
5. the L3 parent node is picked with the eyedropper, then a Graph-stage edit of L4 in the
   editor window is applied and the joint re-projects;
6. a Prepare-stage change of L4 is applied: L3 rejoins with the automatic rule, reported;
7. a hook made from the hook tools on every sacrum control moves the sacrum and its children;
8. the mirrored left hip follows;
9. save and reopen give identical geometry, and the 0.5.1 build refuses the project.
Gizmo, eyedropper and hook-tool steps call the view-model slots their QML controls call; the
viewport is captured after each step for inspection.

    cd tools && uv run --no-sync python graph_attachment_acceptance.py
"""

import json
import statistics
import sys
import time
from pathlib import Path

import graph_editor_acceptance
import graph_scp_document_acceptance as base
import numpy as np
from graph_editor_acceptance import LOG, capture, record, wait_idle
from graph_editor_acceptance import open_editor as open_graph_editor
from PySide6.QtCore import QCoreApplication, Qt
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from shiboken6 import delete

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from anthroforge.application import graph_hooks  # noqa: E402
from anthroforge.desktop import controller_actions as actions  # noqa: E402
from anthroforge.desktop.app import create_engine, open_controller  # noqa: E402
from anthroforge.desktop.qt_profiler import profiler_application  # noqa: E402
from anthroforge.desktop.runtime import native_runtime  # noqa: E402
from tests.test_graph_joints import joint_points  # noqa: E402

OUTPUT = ROOT / "build" / "graph-attachment-acceptance"
PREVIOUS = ROOT / "dist" / "0.5.1" / "AnthroForge.dist" / "AnthroForge.exe"
SEATED = 1e-6  # metres


def entity(context, label):
    return context["controller"].session.document.entity(context["ids"][label])


def children(context):
    return [b[0] for b in base.BONES if b[3]]


def seated(context, step):
    """Every joint point carried through the parent equals the child's own (§5 placement),
    with the graphs where their hooks put them, as evaluation places the children."""
    session = HookedSession(context["controller"].session)
    gaps = {k: float(np.linalg.norm(np.subtract(*joint_points(session, context["ids"][k]))))
            for k in children(context)}
    assert max(gaps.values()) < SEATED, (step, gaps)
    return 1000 * max(gaps.values())


class HookedSession:
    """The session's document with every SCP's graph as its hooks move it."""

    def __init__(self, session):
        document, hooked = session.document, graph_hooks.hooked
        values = [hooked(session.engine, document, e, session.assets) for e in document.entities]
        self.document = HookedDocument({e.id: e for e in values})
        self.engine, self.assets = session.engine, session.assets


class HookedDocument:
    def __init__(self, entities):
        self.entities = entities

    def entity(self, key):
        return self.entities[key]


def origin(context, label):
    return np.reshape(entity(context, label).matrix, (4, 4))[:3, 3].copy()


def centroid(context, label):
    """The bone's surface centroid in world space, in millimetres."""
    item = entity(context, label)
    local = base.surface(context["controller"], item).mean(0) + item.geometry_offset
    return 1000 * (np.reshape(item.matrix, (4, 4)) @ [*local, 1.0])[:3]


def motion(context, before):
    """Centroid travel (mm) and turn (degrees) of each child since `before` was taken."""
    result = {}
    for label, (point, matrix) in before.items():
        turn = np.reshape(entity(context, label).matrix, (4, 4))[:3, :3] @ matrix[:3, :3].T
        angle = np.degrees(np.arccos(np.clip((np.trace(turn) - 1) / 2, -1, 1)))
        result[label] = [float(np.linalg.norm(centroid(context, label) - point)), float(angle)]
    return result


def pose(context, labels):
    matrices = {k: np.reshape(entity(context, k).matrix, (4, 4)) for k in labels}
    return {k: (centroid(context, k), matrices[k]) for k in labels}


def shown_points(display, entity_id):
    graph = display.graphs[entity_id]
    return dict(zip(graph.keys, graph.points, strict=True))


def closest_pair(context):
    """Step 2: the stored pair is the closest parent–child pair of the shown controls."""
    display, ids = context["controller"].graph_display, context["ids"]
    display.show(list(ids.values()))
    for label in children(context):
        item = entity(context, label)
        parent, child = shown_points(display, item.parent), shown_points(display, item.id)
        best = min(np.linalg.norm(p - c) for p in parent.values() for c in child.values())
        stored = np.linalg.norm(parent[item.joint.parent] - child[item.joint.child])
        assert not item.joint.manual and stored <= best + 1e-9, (label, stored, best)
    framed(context, "01-joints")
    record("automatic joints", children=len(children(context)), seated_mm=seated(context, 2))


def framed(context, name):
    """Frame the whole skeleton, keep the selection, and capture the workbench."""
    controller = context["controller"]
    kept, controller.selection = controller.selection, context["ids"]["Sacrum"]
    controller.refresh()
    controller.viewport_view.frameSelection()
    QTest.qWait(400)
    capture(context["main"], name)
    controller.selection = kept
    controller.refresh()


def failures(controller):
    """Failed jobs in Activity and the open issues, recorded for the report."""
    rows = controller.activity_model.rows
    jobs = [(r["label"], r["error"]) for r in rows if r["jobState"] == "failed"]
    record("activity and issues", failed=jobs, issues=controller.issue_panel.state)


def select_control(context, label, key):
    """Pick a control by a ray down onto it, as a viewport click does."""
    display = context["controller"].graph_display
    point = shown_points(display, context["ids"][label])[key]
    assert display.pick((point + (0.0, 0.0, 5.0)).tolist(), [0.0, 0.0, -1.0], 1e-4, True)
    assert display.selected == (context["ids"][label], key.text()), display.selected


def frame_ms(context, values):
    """One gizmo delta in milliseconds: the bone and its children evaluated (§4.2, Q35), the
    workbench refreshed with the result, and the frame showing it rendered."""
    controller, main = context["controller"], context["main"]
    start = time.perf_counter()
    actions.transform_delta(controller, values)
    controller.session.wait(60)
    evaluated = time.perf_counter()
    controller.refresh()
    updated = time.perf_counter()
    return [1000 * (t - start) for t in (evaluated, updated, next_frame(main))]


def next_frame(main):
    """When the workbench next presents a frame."""
    swapped = []
    stamp = lambda: swapped.append(time.perf_counter())  # noqa: E731
    main.frameSwapped.connect(stamp)
    while not swapped:
        QTest.qWait(1)
    main.frameSwapped.disconnect(stamp)  # Only this slot: the workbench presents on this signal.
    return swapped[0]


def gizmo(context, mode, totals):
    controller = context["controller"]
    actions.start_transform(controller, mode)
    times = profiled(lambda: [frame_ms(context, values) for values in totals], mode)
    actions.end_transform(controller)
    controller.session.wait(60)
    controller.refresh()
    return times


def profiled(work, mode):
    """With --profile, the drag's own time by function, cumulative, into the output folder."""
    if "--profile" not in sys.argv:
        return work()
    import cProfile
    import pstats

    profile = cProfile.Profile()
    result = profile.runcall(work)
    with open(OUTPUT / f"profile-{mode}.txt", "w", encoding="utf-8") as stream:
        pstats.Stats(profile, stream=stream).sort_stats("cumulative").print_stats(45)
    return result


def parent_drag(context):
    """Step 3: drag the sacrum control holding L5 with the gizmo; children follow seated."""
    key = entity(context, "L5").joint.parent
    before = pose(context, children(context))
    select_control(context, "Sacrum", key)
    times = gizmo(context, "Move", [[0, 0, 0.0005 * i, 0, 0, 0, 1, 1, 1] for i in range(1, 21)])
    moved = motion(context, before)
    assert min(moved[k][0] for k in ("L5", "L1")) > 1, moved
    framed(context, "02-parent-drag")
    evaluated, updated, rendered = zip(*times, strict=True)
    facts = dict(frames=len(times), evaluated_ms=timing(evaluated), refreshed_ms=timing(updated),
                 rendered_ms=timing(rendered))
    record("parent drag", travel_mm_turn_deg=moved, seated_mm=seated(context, 3), **facts)


def timing(values):
    return dict(median=statistics.median(values), max=max(values))


def scale_l4(context):
    """Step 4: scale the L4 control at the L3 joint ×1.3; the disc spacing changes."""
    spacing = lambda: float(np.linalg.norm(centroid(context, "L3") - centroid(context, "L4")))  # noqa: E731
    before = spacing()
    select_control(context, "L4", entity(context, "L3").joint.parent)
    steps = [1 + 0.06 * i for i in range(1, 6)]
    gizmo(context, "Scale", [[0, 0, 0, 0, 0, 0, s, s, s] for s in steps])
    after = spacing()
    assert abs(after - before) > 0.1, (before, after)
    framed(context, "03-l4-scaled")
    record("L4 scale 1.3", centroid_spacing_mm=[before, after], seated_mm=seated(context, 4))


def eyedropper(context):
    """Step 5a: the Parent node eyedropper on L3 picks another L4 control."""
    controller, ids = context["controller"], context["ids"]
    automatic = entity(context, "L3").joint
    picker, display = controller.graph_picker, controller.graph_display
    picker.start(ids["L4"], "joint.pick", {"entity": ids["L3"]}, "parent", [ids["L4"], ids["L3"]])
    points = shown_points(display, ids["L4"])
    other = nearest_key(points, automatic.parent)
    point = points[other] + (0.0, 0.0, 5.0)
    assert display.pick(point.tolist(), [0.0, 0.0, -1.0], 1e-4, True)  # Consumed by the picker.
    controller.session.wait(60)
    joint = entity(context, "L3").joint
    assert joint.manual and joint.parent == other and not picker.active, joint
    return other


def nearest_key(points, automatic):
    """The end or junction key nearest the automatic one: mid handle ids follow the branch
    geometry, so a Graph-stage edit may remove them."""
    keys = [k for k in points if k != automatic and k.text().startswith("k")]
    return min(keys, key=lambda k: np.linalg.norm(points[k] - points[automatic]))


def editor_run(panel, name, args):
    panel.request(name, args)
    if panel.pending is not None:
        panel.confirm()  # The editor's reset confirmation.
    wait_idle(panel, 300)


def editor_apply(context, edits):
    """Run editor actions on the open bone, Apply, approve the review; the editor's notice."""
    panel, controller = context["panel"], context["controller"]
    for name, args in edits:
        editor_run(panel, name, args)
    panel.applyToDocument()
    context["changes"] = approve(controller)
    controller.session.wait(120)
    base.settle(controller)
    return panel.state["notice"] or panel.state["error"]


def approve(controller):
    """Select all and Apply in the review dialog, once its assessment is ready."""
    review = controller.graph_replacement
    for _ in range(6000):
        state = review.state
        if not review.active:
            return []
        if state.get("state") == "ready" and state.get("changes"):
            changes = [c["description"] for c in state["changes"]]
            review.apply([c["key"] for c in state["changes"]])
            return changes
        controller.refresh()
        QTest.qWait(20)
    raise AssertionError("The review stayed unassessed")


def edit_bone(context, label):
    panel = context["panel"]
    assert panel.editEntity(context["ids"][label]), panel.state["error"]
    wait_idle(panel, 300)
    return panel.current.document


def graph_stage_edit(context):
    """Step 5b: a Graph-stage threshold change of L4 re-projects the picked joint."""
    picked = eyedropper(context)
    threshold = edit_bone(context, "L4").graph.threshold
    notice = editor_apply(context, [("threshold", dict(value=threshold * 1.05 + 1e-4))])
    joint = entity(context, "L3").joint
    framed(context, "04-graph-stage")
    record("graph-stage edit", picked=picked.text(), kept=joint.parent == picked,
           manual=joint.manual, notice=notice, seated_mm=seated(context, 5))


def prepare_change(context):
    """Step 6: a Prepare-stage target change of L4 rebuilds it; L3 rejoins and is reported."""
    faces = edit_bone(context, "L4").preparation.target
    notice = editor_apply(context, [("target", dict(faces=faces + 500)), ("extract", {})])
    states = {k: [entity(context, k).status, entity(context, k).result.error] for k in ("L4", "L3")}
    print("PREPARE", notice, states, flush=True)
    assert "rejoins" in notice and not entity(context, "L3").joint.manual, notice
    context["panel"].closeFile()
    framed(context, "05-prepare")
    facts = dict(notice=notice, review=context["changes"])
    record("prepare-stage change", seated_mm=seated(context, 6), **facts)


def hook_sacrum(context):
    """Step 7: New hook from the hook tools on a picked sacrum control, then link the rest."""
    controller = context["controller"]
    keys = list(shown_points(controller.graph_display, context["ids"]["Sacrum"]))
    pick_sacrum(context, keys[0])
    controller.hook_tools.create("Pelvis hook")
    hook = controller.selection
    for key in keys[1:]:
        pick_sacrum(context, key)
        controller.hook_tools.link(hook)
    assert len(controller.session.document.control(hook).bindings) == len(keys)
    return hook


def pick_sacrum(context, key):
    context["controller"].selection = context["ids"]["Sacrum"]
    select_control(context, "Sacrum", key)
    context["controller"].refresh()


def mirror(context):
    """Step 8 setup: the sacrum mirror shows the left hip; the lumbar chain opts out."""
    controller, ids = context["controller"], context["ids"]
    shift = float(centroid(context, "Sacrum")[0] / 1000)  # The plane through the sacrum.
    controller.run("mirror.configure", dict(target=ids["Sacrum"], enabled=True, shift=shift))
    controller.run("mirror.configure", dict(target=ids["L5"], inherit=False))
    base.settle(controller)
    return f"mirror/{ids['Sacrum']}/{ids['Right hip']}"


def shown_matrix(controller, key):
    return np.reshape(controller.mirror_records[key]["matrix"], (4, 4)).copy()


def hook_move(context):
    """Steps 7-8: moving the hook carries the sacrum, its children and the mirrored hip."""
    controller, instance = context["controller"], mirror(context)
    hook = hook_sacrum(context)
    before = pose(context, ("Sacrum", "L1", "Right hip"))
    left = shown_matrix(controller, instance)
    centre = np.reshape(controller.session.document.control(hook).matrix, (4, 4))[:3, 3]
    shift = centre + (0.0, -0.01, 0.015)
    controller.run("control.transform", dict(control=hook, values=[*shift, 10, 0, 0, 1, 1, 1]))
    base.settle(controller)
    moved = motion(context, before)
    assert min(v[0] for v in moved.values()) > 1, moved
    framed(context, "06-hook-mirror")
    record("hook moves bone and children", travel_mm_turn_deg=moved, seated_mm=seated(context, 7))
    mirrored(context, instance, left)


def mirrored(context, instance, left):
    """Step 8: the shown left hip is the reflection of the right hip where it now stands."""
    controller, hip = context["controller"], entity(context, "Right hip")
    mirrors = controller.session.document.mirrors
    rule = mirrors.plane(mirrors.instances[instance])
    expected = np.reshape(rule.frame, (4, 4)) @ np.reshape(hip.matrix, (4, 4))
    shown = shown_matrix(controller, instance)
    assert np.allclose(shown, expected, atol=1e-9), (shown, expected)
    travel = float(1000 * np.linalg.norm(shown[:3, 3] - left[:3, 3]))
    assert travel > 1, travel
    record("mirrored hip follows", travel_mm=travel)


def save_and_refuse(context):
    """Step 9: identical after reopening; the 0.5.1 build refuses the project."""
    controller, project = context["controller"], OUTPUT / "lumbar pelvis 052.anthroforge"
    entities = base.reopened_identically(controller, project)
    record("save and reopen", version=base.version(project), entities=entities, identical=True)
    return project


def previous_build_refuses(project):
    import subprocess

    command = [str(PREVIOUS), "--smoke-test", "--project", str(project)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=600)
    report = json.loads(next(t for t in result.stdout.splitlines() if t.startswith("{")))
    assert report["entities"] == 0 and report["warnings"], report
    record("0.5.1 refuses", warnings=report["warnings"], entities=report["entities"])


def bones(context):
    """Build and bring in the bones, or reopen them from an earlier run with --reuse."""
    controller, cache = context["controller"], OUTPUT / "bones.anthroforge"
    if "--reuse" in sys.argv and cache.exists():
        controller.run("open", dict(path=str(cache)))
        base.settle(controller)
        context["ids"].update(json.loads(cache.with_suffix(".json").read_text(encoding="utf-8")))
        return
    for index, bone in enumerate(base.BONES):
        base.bring_in(context, index, bone)
    controller.run("save", dict(path=str(cache), blocked_policy="wait"))
    cache.with_suffix(".json").write_text(json.dumps(context["ids"]), encoding="utf-8")


def exercise(context):
    bones(context)
    for step in (closest_pair, parent_drag, scale_l4, graph_stage_edit, prepare_change, hook_move):
        step(context)
    failures(context["controller"])
    return save_and_refuse(context)


def run():
    controller, warnings = open_controller(None), []
    engine = create_engine(controller, warnings)
    engine.warnings.connect(lambda errors: print("QML:", [e.toString() for e in errors]))
    try:
        main = engine.rootObjects()[0]
        editor = open_graph_editor(main)
        context = dict(controller=controller, main=main, editor=editor, ids={})
        project = exercise(context | dict(panel=controller.graph_editor))
        assert not warnings, warnings
    finally:
        controller.close()
        delete(engine)
    previous_build_refuses(project)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    graph_editor_acceptance.OUTPUT = base.OUTPUT = OUTPUT
    QQuickStyle.setStyle("Basic")
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_DontUseNativeDialogs)
    with native_runtime():
        app = profiler_application()
        run()
        delete(app)
    (OUTPUT / "steps.json").write_text(json.dumps(LOG, indent=1), encoding="utf-8")
    print(json.dumps(dict(graph_attachment_acceptance=True, output=str(OUTPUT), steps=len(LOG))))


if __name__ == "__main__":
    main()
