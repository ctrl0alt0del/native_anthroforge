import AnthroForge.Desktop 1.0
import QtQuick

Item {
    id: editor
    required property var viewport
    required property var keyboard
    required property var handleOverlay
    readonly property var interaction: App.authoring.curveInteraction
    readonly property bool dragging: drag !== null
    readonly property bool previewActive: visible && !App.runtime.state.unpickable_categories.includes("curves") && (viewport.insertPointTool || keyboard.held("insertPoint")) &&
        !viewport.transforming && !viewport.navigating && viewport.pointerPosition.x >= 0
    property var pending: null
    property var drag: null
    property string signature: ""
    visible: !App.shortcutComparison.before && !viewport.measuring && App.authoring.visible && App.authoring.state.editing && App.authoring.state.category === "CURVE" &&
        !!App.authoring.state.curves?.length && !App.selection.selectedData.readonly && !keyboard.blocked
    function refreshPreview() {
        if(!previewActive) { interaction.clearPreview(); signature=""; return; }
        const p=viewport.pointerPosition, key=JSON.stringify([p,viewport.cameraState,viewport.distance,width,height,App.runtime.state.revision]);
        if(key===signature) return;
        signature=key;
        const ray=viewport.worldRay(p.x,p.y);
        interaction.updatePreview(ray.origin,ray.direction);
    }
    function press(mouse) {
        viewport.forceActiveFocus(); viewport.pointerPosition=Qt.point(mouse.x,mouse.y);
        if(previewActive) { insertAtPointer(mouse); return }
        if(keyboard.matches("deeperSelection",mouse.modifiers)) { mouse.accepted=false; return; }
        const extend = keyboard.matches("extendSelection", mouse.modifiers)
        const hit = interaction.pressComponent(handleOverlay.hit(mouse.x, mouse.y), extend)
        if(!hit.key) { mouse.accepted=false; return; }
        pending={x:mouse.x,y:mouse.y,pivot:hit.position,extend:extend};
    }
    function insertAtPointer(mouse) {
        signature = ""
        refreshPreview()
        const world = interaction.state.preview.position
        if (!world || !viewport.pointInFront(world)) return
        const screen = viewport.projectPoint(...world)
        if (Math.hypot(screen.x - mouse.x, screen.y - mouse.y) > 10) return
        if (interaction.insert()) viewport.insertPointTool = false
        signature = ""
    }
    function move(mouse) {
        viewport.pointerPosition=Qt.point(mouse.x,mouse.y);
        if (!pending && !drag) handleOverlay.hoveredKey = handleOverlay.hit(mouse.x, mouse.y)
        if(pending && Math.hypot(mouse.x-pending.x,mouse.y-pending.y)>=4) {
            interaction.beginPointDrag(pending.extend);
            if(App.viewport.beginTransform("Move")) drag=pending;
            pending=null;
        }
        updateDrag();
    }
    function updateDrag() {
        if(!drag) return;
        const p=viewport.pointerPosition, ray=viewport.worldRay(p.x,p.y);
        const delta=viewport.screenTranslationAt({x:p.x-drag.x,y:p.y-drag.y},drag.pivot);
        const values=interaction.movement(ray.origin,ray.direction,delta.concat([0,0,0,1,1,1]),keyboard.held("snapSurface"));
        App.viewport.transformDelta(values);
    }
    function finish(cancel) {
        if(drag) App.viewport.endTransform(cancel);
        else if(pending && !cancel) interaction.clickPoint(pending.extend);
        drag=null; pending=null; interaction.clearSnap(); signature="";
    }
    function rebase() {
        if(!drag) return;
        const p=viewport.pointerPosition;
        drag={x:p.x,y:p.y,pivot:App.authoring.transformData.trs.slice(0,3),extend:drag.extend};
    }
    onPreviewActiveChanged: refreshPreview()
    onVisibleChanged: { if(!visible) { viewport.insertPointTool = false; finish(true); interaction.clearPreview(); } }
    MouseArea {
        anchors.fill: parent; acceptedButtons: Qt.LeftButton; hoverEnabled: true
        cursorShape: editor.previewActive ? Qt.CrossCursor : editor.dragging ? Qt.SizeAllCursor : Qt.ArrowCursor
        onPressed: mouse => editor.press(mouse)
        onPositionChanged: mouse => editor.move(mouse)
        onReleased: editor.finish(false)
        onCanceled: editor.finish(true)
        onExited: {
            editor.handleOverlay.hoveredKey = ""
            if (!viewport.transforming) viewport.pointerPosition = Qt.point(-1, -1)
        }
        onWheel: wheel => wheel.accepted=false
    }
    Timer { interval: 25; repeat: true; running: editor.previewActive; onTriggered: editor.refreshPreview() }
    Connections { target: App.selection; function onSelectionChanged() { editor.viewport.insertPointTool = false } }
    Connections { target: keyboard; function onModifiersChanged() { editor.updateDrag(); } }
    Connections { target: App.authoring; function onGeometryChanged() { editor.signature=""; } }
}
