"""Graph SCPs in the document with real Qt input (specification_051 §6).

The sacrum, L5–L1 and the right hip are built in the SCP graph editor window and enter the main
document alternately through Import mesh and the editor's File > Add to document, each with the
selected SCP as parent. L3 is then reshaped and saved as a second file, an anchor is attached to
its surface, and Replace source takes the edited file: the anchor follows. The left hip is a
document mirror instance. The project is saved, reopened with identical geometry, and the 0.5.0
build refuses it. File dialogs are Qt's own and are dismissed: the chosen paths go to the same
slots. Document steps that milestone 2 left unchanged (mirror, anchor, save) use their commands.

    cd tools && uv run --no-sync python graph_scp_document_acceptance.py

The anchor needs the CUDA attachment library. Where build/dev has none, point
ANTHROFORGE_ATTACHMENT_LIBRARY_DIR at a runtime that does, built from the same native sources.
"""

import json
import subprocess
import sys
import zipfile
from pathlib import Path

import graph_editor_acceptance
import numpy as np
from graph_editor_acceptance import (
    LOG,
    capture,
    click_at,
    items,
    press,
    project,
    record,
    type_value,
    wait_idle,
)
from graph_editor_acceptance import open_editor as open_graph_editor
from graph_editor_acceptance_graph import arrays, controls
from PySide6.QtCore import QCoreApplication, QMetaObject, Qt, QUrl
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtTest import QTest
from shiboken6 import delete
from ui_acceptance import find

from anthroforge.application import graph_assets
from anthroforge.application import graph_scp_file as codec
from anthroforge.desktop.app import create_engine, open_controller
from anthroforge.desktop.qt_profiler import profiler_application
from anthroforge.desktop.runtime import native_runtime
from anthroforge.native import attachment_domains
from anthroforge.native.scp_attachment_adapter import geometry_asset

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "build" / "graph-scp-document-acceptance"
SOURCES = Path("E:/development/bodyparts3d")
PREVIOUS = ROOT / "dist" / "0.5.0" / "AnthroForge.dist" / "AnthroForge.exe"
# Label, BodyParts3D file, symmetric (mirrored half in the editor), parent label.
BONES = (
    ("Sacrum", "FMA16202", True, None),
    ("L5", "FMA13076", True, "Sacrum"),
    ("L4", "FMA13075", True, "L5"),
    ("L3", "FMA13074", True, "L4"),
    ("L2", "FMA13073", True, "L3"),
    ("L1", "FMA13072", True, "L2"),
    ("Right hip", "FMA16586", False, "Sacrum"),
)


def settle(controller):
    controller.session.wait(60)
    controller.refresh()
    QTest.qWait(300)


def build(editor, panel, mesh, symmetric):
    """New from mesh, a mirrored half for a symmetric bone, then the graph."""
    panel.newFromMesh(QUrl.fromLocalFile(str(mesh)).toString(), 0.001, False)
    wait_idle(panel, 120)
    if symmetric:
        for step in ("Fit plane", "Mirror half"):
            press(editor, step)
            wait_idle(panel, 120)
    press(editor, "Extract graph")
    wait_idle(panel, 300)
    assert panel.state["graph"]["available"], panel.state["error"]


def add_from_menu(editor, panel):
    press(editor, "File")
    press(editor, "Add to document")
    assert panel.state["notice"].startswith("Added"), panel.state["error"]


def import_by_dialog(main, panel, path):
    """Save the bone as .afgraph, then Import mesh with it; the dialog asks no units."""
    assert panel.saveAs(QUrl.fromLocalFile(str(path)).toString()), panel.state["error"]
    main.setProperty("chosenImport", QUrl.fromLocalFile(str(path)).toString())
    assert QMetaObject.invokeMethod(find(main, "importOptions"), "open", Qt.DirectConnection)
    QTest.qWait(400)
    units = [i for i in items(main) if i.property("text") == "Source units (required)"]
    assert units and not any(i.isVisible() for i in units), "A graph SCP asked for units"
    press(main, "Import")


def new_entity(controller, before):
    added = [i for i in controller.session.document.entities if i.id not in before]
    assert len(added) == 1, [i.name for i in added]
    return added[0]


def surface(controller, item):
    return controller.session.assets[item.result.asset].mesh.array(0)


def stl_vertices(mesh):
    data = mesh.read_bytes()
    count = int(np.frombuffer(data[80:84], np.uint32)[0])
    layout = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    return np.frombuffer(data[84 : 84 + 50 * count], layout)["v"].reshape(-1, 3) * 0.001


def placement(controller, item, mesh):
    """Bounding-box offset in millimetres between the SCP's surface and its source mesh."""
    vertices, source = surface(controller, item), stl_vertices(mesh)
    low = np.abs(vertices.min(0) - source.min(0)).max()
    high = np.abs(vertices.max(0) - source.max(0)).max()
    return 1000 * float(max(low, high))


def bring_in(context, index, bone):
    """Build one bone and bring it in, alternating the two entry points."""
    label, name, symmetric, parent = bone
    controller, editor, panel = context["controller"], context["editor"], context["panel"]
    mesh, before = SOURCES / f"{name}.stl", {i.id for i in controller.session.document.entities}
    build(editor, panel, mesh, symmetric)
    if parent:
        controller.selection_view.select(context["ids"][parent])
    route = "Add to document" if index % 2 else "Import mesh"
    if index % 2:
        add_from_menu(editor, panel)
    else:
        import_by_dialog(context["main"], panel, OUTPUT / f"{label}.afgraph")
    settle(controller)
    checked(context, label, new_entity(controller, before), mesh, route)


def checked(context, label, item, mesh, route):
    controller, parent = context["controller"], dict((b[0], b[3]) for b in BONES)[label]
    assert item.primitive.kind == "GRAPH" and item.result.status == "ready", item.result.error
    assert item.parent == context["ids"].get(parent, ""), (item.parent, parent)
    assert np.allclose(item.matrix, np.eye(4).ravel()), item.matrix
    context["ids"][label] = item.id
    offset = placement(controller, item, mesh)
    assert offset < 6, offset
    record("bring in", bone=label, route=route, name=item.name, parent=parent, bbox_mm=offset)


def reshape_l3(context):
    """Widen one L3 control in Shape and save it as a second file for Replace source."""
    editor, panel = context["editor"], context["panel"]
    press(editor, "Shape")
    control = pick_control(editor, panel)
    type_value(editor, "Width", 1.3)
    edited = OUTPUT / "L3 edited.afgraph"
    assert panel.saveAs(QUrl.fromLocalFile(str(edited)).toString()), panel.state["error"]
    capture(editor, "01-l3-edited")
    record("reshape L3", control=control, file=edited.name)
    return edited


def pick_control(editor, panel):
    """Click the first branch control in the viewport; it becomes the Shape selection."""
    control = int(np.flatnonzero(arrays(panel)["control_kind"] == 2)[0])
    shown = np.asarray(arrays(panel)["control_points"]) + controls(panel)[:, 0:3]
    click_at(editor, project(editor, shown[control]))
    selection = panel.state["shape"]["selection"]
    assert selection and selection["index"] == control, selection
    return control


def anchor(context, edited):
    """Attach a point to L3 at the vertex the edit moves most."""
    controller = context["controller"]
    item = controller.session.document.entity(context["ids"]["L3"])
    before = surface(controller, item)
    after = graph_assets.surface(controller.session.engine, codec.load(edited))[0]
    vertex = int(np.argmax(np.linalg.norm(after - before, axis=1)))
    point = controller.run("construction.point.create", dict(position=before[vertex].tolist()))
    run = dict(source=point, parent=item.id)
    key = controller.run("construction.point.attach", run)["object_id"]
    settle(controller)
    return key, vertex


def replace_source(context, edited, key, vertex):
    """Replace source through the inspector button; the anchor follows the reshaped surface."""
    controller, main = context["controller"], context["main"]
    controller.selection_view.select(context["ids"]["L3"])
    settle(controller)
    press_replace(main)
    dialog = find(main, "replacementFile")
    assert dialog.property("visible"), "Replace source did not ask for a file"
    assert dialog.property("nameFilters") == ["Graph SCP (*.afgraph)"]
    assert QMetaObject.invokeMethod(dialog, "reject", Qt.DirectConnection)
    controller.mesh_replacement.assess(str(edited))
    settle(controller)
    followed(context, edited, key, vertex)


def press_replace(main):
    """The Source mesh topic's button names the graph SCP case and asks for a file."""
    show_topic(main, "Source mesh")
    button = find(main, "replaceImportedMesh")
    assert button.property("visible") and button.property("enabled"), button.property("hint")
    assert button.property("text") == "Replace graph SCP source"
    assert QMetaObject.invokeMethod(button, "clicked", Qt.DirectConnection)
    QTest.qWait(400)


def show_topic(main, topic):
    """Choose an inspector topic, as its navigation menu does."""
    inspector = next(
        i for i in items(main) if i.metaObject().className().startswith("Inspector_QMLTYPE")
    )
    inspector.setProperty("requestedTopic", topic)
    QTest.qWait(300)


def followed(context, edited, key, vertex):
    controller = context["controller"]
    item = controller.session.document.entity(context["ids"]["L3"])
    assets = controller.session.assets
    assert assets[item.primitive.source].graph == edited.read_bytes(), "Source not replaced"
    target = surface(controller, item)[vertex]
    point = np.asarray(controller.session.document.object(key).resolved_position)
    child = controller.session.document.entity(context["ids"]["L2"])
    assert child.result.status == "ready", child.result.error
    miss = 1000 * float(np.linalg.norm(point - target))
    assert miss < 0.01, miss
    record("replace source", anchor_miss_mm=miss, child_ready=True)


def mirror_hip(context):
    """The left hip is the sacrum's mirror child; the lumbar chain opts out of the mirror."""
    controller, ids = context["controller"], context["ids"]
    controller.run("mirror.configure", dict(target=ids["Sacrum"], enabled=True))
    controller.run("mirror.configure", dict(target=ids["L5"], inherit=False))
    settle(controller)
    instances = controller.session.document.mirrors.instances
    hip = f"mirror/{ids['Sacrum']}/{ids['Right hip']}"
    assert hip in instances, sorted(instances)
    lumbar = [k for k in instances if k.endswith(ids["L5"])]
    assert not lumbar, lumbar
    capture(context["main"], "02-document")
    record("mirror left hip", instance=hip, instances=len(instances))


def geometry(controller):
    document = controller.session.document
    return {i.id: surface(controller, i).copy() for i in document.entities if i.result.asset}


def save_and_reopen(context):
    controller, project = context["controller"], OUTPUT / "lumbar pelvis.anthroforge"
    entities = reopened_identically(controller, project)
    checked = surface_attachments(controller)
    facts = dict(entities=entities, identical=True, surface_attachments=checked)
    record("save and reopen", version=version(project), **facts)
    return project


def reopened_identically(controller, project):
    before = geometry(controller)
    controller.run("save", dict(path=str(project), blocked_policy="wait"))
    controller.run("open", dict(path=str(project)))
    settle(controller)
    after = geometry(controller)
    assert before.keys() == after.keys()
    assert all(np.array_equal(before[k], after[k]) for k in before), "Reopened geometry differs"
    return len(after)


def surface_attachments(controller):
    """Every surface-attached child's retained domain still matches its parent's surface, as
    evaluation requires after reopening (a replaced source must not leave it stale)."""
    document, assets = controller.session.document, controller.session.assets
    children = [e for e in document.entities if e.parent]
    for child in children:
        parent = document.entity(child.parent)
        mesh = assets[geometry_asset(parent)].mesh
        reference = assets[child.attachment.material_asset].mesh
        attachment_domains.require(mesh, reference, parent, child.attachment.material_domain)
    return len(children)


def reopens_cleanly(project):
    """A fresh source process opens the project with every SCP and no evaluation warning."""
    command = [sys.executable, "-m", "anthroforge.desktop.app", "--smoke-test", "--project"]
    result = subprocess.run([*command, str(project)], capture_output=True, text=True, timeout=600)
    report = json.loads(next(t for t in result.stdout.splitlines() if t.startswith("{")))
    assert not report["warnings"] and report["entities"] == len(BONES), report["warnings"]
    record("fresh reopen", entities=report["entities"], warnings=0)


def version(project):
    with zipfile.ZipFile(project) as archive:
        return json.loads(archive.read("manifest.json"))["version"]


def previous_build_refuses(project):
    """The packaged 0.5.0 build opens the project in its smoke test and must refuse it."""
    command = [str(PREVIOUS), "--smoke-test", "--project", str(project)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=600)
    report = json.loads(next(t for t in result.stdout.splitlines() if t.startswith("{")))
    refusal = "Unsupported AnthroForge project format/version."
    assert refusal in report["warnings"] and report["entities"] == 0, report["warnings"]
    record("0.5.0 refuses", warning=refusal, entities=report["entities"])


def exercise(context):
    for index, bone in enumerate(BONES):
        bring_in(context, index, bone)
        if bone[0] == "L3":
            context["edited"] = reshape_l3(context)
    key, vertex = anchor(context, context["edited"])
    replace_source(context, context["edited"], key, vertex)
    mirror_hip(context)
    return save_and_reopen(context)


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
    reopens_cleanly(project)  # Both once this app has released the project.
    previous_build_refuses(project)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    graph_editor_acceptance.OUTPUT = OUTPUT  # Its captures land here.
    QQuickStyle.setStyle("Basic")
    # Qt's own file dialogs: a native one cannot be dismissed by script as soon as it opens.
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_DontUseNativeDialogs)
    with native_runtime():
        app = profiler_application()
        run()
        delete(app)
    (OUTPUT / "steps.json").write_text(json.dumps(LOG, indent=1), encoding="utf-8")
    print(json.dumps(dict(graph_scp_document_acceptance=True, output=str(OUTPUT), steps=len(LOG))))


if __name__ == "__main__":
    main()
