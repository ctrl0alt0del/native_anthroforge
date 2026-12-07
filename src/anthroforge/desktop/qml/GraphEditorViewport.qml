import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick3D
import AnthroForge.Native 1.0

// The SCP graph editor viewport: the bone, the mirror plane and its reflection, and the graph
// drawn over the bone so every control stays pickable. Picking and drags go to App.graphEditor.
Item {
    id: viewport
    clip: true
    readonly property var service: App.graphEditor
    readonly property var scene: service.sceneData
    readonly property var editorState: service.state
    readonly property string stage: editorState.stage || "Preparation"
    property var target: [0, 0, 0]
    property real yaw: 25
    property real pitch: -15
    property real distance: 1
    property bool xray: true
    property bool showGraph: true
    property string toolMode: "Move"
    readonly property real size: scene.size || 1
    readonly property real gizmoSize: distance * 1.1 * 90 / Math.max(1, height)
    readonly property bool dragging: gizmo.dragging || pointer.restDragging

    function frame() {
        target = scene.center || [0, 0, 0];
        distance = Math.max(1e-4, size * 1.5);
    }
    function pixelAtUnitDepth() { return 2 * Math.tan(camera.fieldOfView * Math.PI / 360) / Math.max(1, height); }
    function worldRay(x, y) {
        const f = pixelAtUnitDepth();
        const o = camera.mapPositionToScene(Qt.vector3d(0, 0, 0));
        const d = camera.mapDirectionToScene(Qt.vector3d((x - width / 2) * f, (height / 2 - y) * f, -1));
        return {origin: [o.x, -o.z, o.y], direction: [d.x, -d.z, d.y]};
    }
    function forward() { const d = camera.mapDirectionToScene(Qt.vector3d(0, 0, -1)); return [d.x, -d.z, d.y]; }
    function projectPoint(x, y, z) {
        const p = camera.mapPositionFromScene(Qt.vector3d(x, z, -y));
        const magnification = height / (2 * Math.max(camera.clipNear, -p.z) * Math.tan(camera.fieldOfView * Math.PI / 360));
        return Qt.point(width / 2 + p.x * magnification, height / 2 - p.y * magnification);
    }
    function screenTranslation(delta) {
        const pivot = editorState.gizmo?.center || target;
        const local = camera.mapPositionFromScene(Qt.vector3d(pivot[0], pivot[2], -pivot[1]));
        const scale = Math.max(camera.clipNear, -local.z) * pixelAtUnitDepth();
        const d = camera.mapDirectionToScene(Qt.vector3d(delta.x * scale, -delta.y * scale, 0));
        return [d.x, -d.z, d.y];
    }
    function orbit(dx, dy) { yaw -= dx * 0.3; pitch = Math.max(-89, Math.min(89, pitch - dy * 0.3)); }
    function pan(dx, dy) {
        const s = distance * pixelAtUnitDepth();
        const shift = camera.mapDirectionToScene(Qt.vector3d(-dx * s, dy * s, 0));
        target = [target[0] + shift.x, target[1] - shift.z, target[2] + shift.y];
    }
    function zoom(steps) { distance = Math.max(size * 0.02, Math.min(size * 40, distance * Math.pow(0.88, steps))); }
    function cancelDrag() { gizmo.cancel(); pointer.cancel(); }

    property bool framed: false
    Connections {
        target: viewport.service
        function onFileChanged() { viewport.framed = false; }
        function onSceneChanged() { if (viewport.scene.meshes.length && !viewport.framed) { viewport.framed = true; viewport.frame(); } }
    }

    View3D {
        id: view; anchors.fill: parent; camera: camera
        environment: SceneEnvironment { clearColor: Theme.canvas; backgroundMode: SceneEnvironment.Color; antialiasingMode: SceneEnvironment.MSAA; antialiasingQuality: SceneEnvironment.High }
        Node {
            position: Qt.vector3d(viewport.target[0], viewport.target[2], -viewport.target[1])
            eulerRotation: Qt.vector3d(viewport.pitch, viewport.yaw, 0)
            PerspectiveCamera { id: camera; z: viewport.distance; clipNear: viewport.distance / 1000; clipFar: viewport.distance * 100; fieldOfView: 40 }
            DirectionalLight { eulerRotation: Qt.vector3d(-25, -30, 0); brightness: 1.0 }
        }
        DirectionalLight { eulerRotation: Qt.vector3d(35, 140, 0); brightness: 0.55 }
        Node {
            eulerRotation.x: -90
            Repeater3D {
                model: viewport.scene.meshes
                delegate: Model {
                    required property var modelData
                    readonly property string role: modelData.role
                    objectName: "graphEditorMesh_" + role + "_" + modelData.chunk
                    geometry: MeshGeometry { assetId: modelData.handle; chunk: modelData.chunk }
                    opacity: role === "plane" ? 0.16 : role === "reflection" ? 0.32 : viewport.stage !== "Preparation" && viewport.xray ? 0.42 : 1
                    materials: role === "bone" ? boneMaterial : role === "plane" ? planeMaterial : reflectionMaterial
                }
            }
        }
        PrincipledMaterial { id: boneMaterial; baseColor: "#d9d1c3"; roughness: 0.62; metalness: 0; cullMode: Material.BackFaceCulling }
        DefaultMaterial { id: planeMaterial; diffuseColor: Theme.handleColor; lighting: DefaultMaterial.NoLighting; cullMode: Material.NoCulling }
        DefaultMaterial { id: reflectionMaterial; diffuseColor: "#9aa7b8"; cullMode: Material.NoCulling }
    }
    View3D {
        id: overlay; anchors.fill: parent; camera: overlayCamera; visible: viewport.showGraph
        environment: SceneEnvironment { backgroundMode: SceneEnvironment.Transparent; antialiasingMode: SceneEnvironment.MSAA; antialiasingQuality: SceneEnvironment.High }
        Node {
            position: Qt.vector3d(viewport.target[0], viewport.target[2], -viewport.target[1])
            eulerRotation: Qt.vector3d(viewport.pitch, viewport.yaw, 0)
            PerspectiveCamera { id: overlayCamera; z: viewport.distance; clipNear: viewport.distance / 1000; clipFar: viewport.distance * 100; fieldOfView: 40 }
        }
        Node {
            eulerRotation.x: -90
            GraphEditorStroke { points: viewport.scene.lines?.pruned || []; stroke: viewport.size * 0.0012; color: "#7d8a99" }
            GraphEditorStroke { points: viewport.scene.lines?.branches || []; stroke: viewport.size * 0.0022; color: Theme.controlColor }
            GraphEditorStroke { points: viewport.scene.lines?.selected || []; stroke: viewport.size * 0.0032; color: Theme.accent }
            GraphEditorPoints { points: viewport.scene.points?.handles || []; radius: viewport.size * 0.0055; color: Theme.handleColor }
            GraphEditorPoints { points: viewport.scene.points?.ends || []; radius: viewport.size * 0.0055; color: Theme.controlColor }
            GraphEditorPoints { points: viewport.scene.points?.junctions || []; radius: viewport.size * 0.008; color: Theme.curvePointColor }
            GraphEditorPoints { points: viewport.scene.points?.root || []; radius: viewport.size * 0.012; color: Theme.snapColor }
            GraphEditorPoints { points: viewport.scene.points?.selected || []; radius: viewport.size * 0.011; color: Theme.accent }
        }
    }
    MouseArea {
        id: pointer
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
        property point start
        property point last
        property bool moved: false
        property bool restDragging: false
        property bool restArmed: false
        function cancel() { if (restDragging) viewport.service.gesture.endRest(true); restDragging = false; restArmed = false; }
        onPressed: mouse => {
            viewport.forceActiveFocus();
            start = Qt.point(mouse.x, mouse.y); last = start; moved = false;
            restArmed = mouse.button === Qt.LeftButton && viewport.stage === "Graph" && viewport.pickAt(mouse.x, mouse.y) && viewport.editorState.graph?.selection?.movable === true;
        }
        onPositionChanged: mouse => {
            if (!pressed) return;
            const dx = mouse.x - last.x, dy = mouse.y - last.y;
            if (!moved && Math.abs(mouse.x - start.x) + Math.abs(mouse.y - start.y) < Qt.styleHints.startDragDistance) return;
            moved = true; last = Qt.point(mouse.x, mouse.y);
            if (restArmed) { restDragging = true; const ray = viewport.worldRay(mouse.x, mouse.y); viewport.service.gesture.dragRest(ray.origin, ray.direction, viewport.forward()); return; }
            if (mouse.buttons & Qt.MiddleButton || (mouse.modifiers & Qt.ShiftModifier)) viewport.pan(dx, dy); else viewport.orbit(dx, dy);
        }
        onReleased: mouse => {
            if (restDragging) { restDragging = false; restArmed = false; viewport.service.gesture.endRest(false); return; }
            restArmed = false;
            if (!moved && mouse.button === Qt.LeftButton && viewport.stage === "Shape") viewport.pickAt(mouse.x, mouse.y);
        }
        onCanceled: cancel()
        onWheel: wheel => viewport.zoom(wheel.angleDelta.y / 120)
        onDoubleClicked: mouse => { if (mouse.button === Qt.MiddleButton || !viewport.editorState.gizmo?.visible) viewport.frame(); }
    }
    function pickAt(x, y) {
        const ray = worldRay(x, y);
        return service.pick(ray.origin, ray.direction, pixelAtUnitDepth());
    }
    GraphEditorGizmo { id: gizmo; anchors.fill: parent; viewport: viewport }
    Keys.onEscapePressed: event => { if (viewport.dragging) { viewport.cancelDrag(); event.accepted = true; } else event.accepted = false; }
    Keys.onPressed: event => {
        if (event.modifiers !== Qt.NoModifier) return;
        const modes = {[Qt.Key_W]: "Move", [Qt.Key_E]: "Rotate", [Qt.Key_R]: "Scale"};
        if (event.key === Qt.Key_F) { viewport.frame(); event.accepted = true; }
        else if (modes[event.key] && (viewport.editorState.gizmo?.modes || []).includes(modes[event.key])) { viewport.toolMode = modes[event.key]; event.accepted = true; }
        else if (event.key === Qt.Key_Delete && viewport.stage === "Graph") { viewport.deleteSelection(); event.accepted = true; }
    }
    function deleteSelection() {
        const selection = editorState.graph?.selection;
        if (selection?.kind === "branch" && selection.leaf) service.request("delete", {branch: selection.index});
    }
    Rectangle {
        visible: !viewport.editorState.active
        anchors.centerIn: parent; width: 360; height: emptyColumn.implicitHeight + 2 * Theme.sectionGap
        color: "transparent"
        Column {
            id: emptyColumn; anchors.centerIn: parent; spacing: Theme.gap; width: parent.width - 2 * Theme.sectionGap
            Label { width: parent.width; text: "No bone open"; color: Theme.text; font.pixelSize: 15; font.weight: Font.DemiBold; horizontalAlignment: Text.AlignHCenter }
            Label { width: parent.width; text: "Start from one bone mesh (OBJ, STL or PLY), or open a graph SCP file."; color: Theme.muted; wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter }
        }
    }
}
