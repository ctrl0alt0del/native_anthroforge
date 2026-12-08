import AnthroForge.Desktop 1.0
import QtQuick
import "GizmoGeometry.js" as Geometry
import "GizmoPaint.js" as Paint

// The editor's transform gizmo, drawn with the workbench gizmo's geometry and paint. It moves and
// tilts the mirror plane in Preparation and moves, turns and scales the selected control in Shape.
// Scale uses the node frame: the centre scales uniformly, W and T scale width and thickness.
Item {
    id: gizmo
    objectName: "graphEditorGizmo"
    required property var viewport
    readonly property var target: viewport.editorState.gizmo || ({})
    readonly property string mode: (target.modes || []).includes(viewport.toolMode) ? viewport.toolMode : "Move"
    property var geometry: null
    property var hover: null
    property var drag: null
    property string signature: ""
    readonly property bool dragging: drag !== null
    visible: !!target.visible && viewport.editorState.active && !viewport.editorState.busy

    function refresh() {
        if (!visible) { geometry = null; canvas.requestPaint(); return; }
        const key = JSON.stringify([target.center, target.frame, mode, viewport.gizmoSize, viewport.target, viewport.yaw, viewport.pitch, width, height]);
        if (signature === key) return;
        signature = key;
        geometry = shaped(Geometry.geometry(viewport.projectPoint, target.center, viewport.gizmoSize, mode, target.frame));
        canvas.requestPaint();
    }
    function shaped(g) {
        if (mode !== "Scale") return g;
        g.axes[0] = Geometry.point(0, 0);
        g.labels = ["", "W", "T"];
        return g;
    }
    function send(values) {
        if (viewport.stage === "Preparation") viewport.service.gesture.dragPlane(drag.mode, values);
        else viewport.service.gesture.dragControl(drag.mode, values);
    }
    function finish(cancel) {
        if (!drag) return;
        if (viewport.stage === "Preparation") viewport.service.gesture.endPlane(cancel);
        else viewport.service.gesture.endControl(cancel);
        drag = null; canvas.requestPaint();
    }
    function cancel() { finish(true); }
    function begin(mouse) {
        const p = Geometry.point(mouse.x, mouse.y), hit = geometry ? Geometry.hit(geometry, mode, p) : null;
        if (!hit) { mouse.accepted = false; return; }
        viewport.forceActiveFocus();
        const angle = hit.kind === "ring" ? Geometry.rotationAngle(geometry, hit.axis, p, viewport.worldRay) : null;
        drag = {start: p, hit: hit, geometry: geometry, mode: mode, total: 0, angle: angle};
    }
    function move(mouse) {
        const p = Geometry.point(mouse.x, mouse.y);
        hover = geometry ? Geometry.hit(geometry, mode, p) : null;
        if (drag) send(Geometry.values(drag, p, mouse.modifiers & Qt.ShiftModifier, viewport.screenTranslation, viewport.worldRay));
        canvas.requestPaint();
    }
    Canvas {
        id: canvas; anchors.fill: parent
        onPaint: {
            const ctx = getContext("2d"); ctx.clearRect(0, 0, width, height);
            if (gizmo.geometry && gizmo.visible) Paint.draw(ctx, gizmo.geometry, gizmo.geometry.mode, gizmo.drag ? gizmo.drag.hit : gizmo.hover);
        }
    }
    MouseArea {
        anchors.fill: parent; acceptedButtons: Qt.LeftButton; hoverEnabled: true
        enabled: gizmo.visible
        cursorShape: gizmo.hover || gizmo.drag ? Qt.SizeAllCursor : Qt.ArrowCursor
        onPressed: mouse => gizmo.begin(mouse)
        onPositionChanged: mouse => gizmo.move(mouse)
        onReleased: gizmo.finish(false)
        onCanceled: gizmo.cancel()
        onWheel: wheel => wheel.accepted = false
        onExited: { gizmo.hover = null; canvas.requestPaint(); }
    }
    onVisibleChanged: { if (!visible) cancel(); signature = ""; refresh(); }
    onModeChanged: { cancel(); signature = ""; refresh(); }
    Connections { target: gizmo.Window.window; function onFrameSwapped() { gizmo.refresh(); } }
}
