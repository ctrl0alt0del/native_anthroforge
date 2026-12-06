import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls

MouseArea {
    id: knife
    objectName: "splitKnife"
    required property var viewport
    property string owner: ""
    property string sourceSelection: ""
    property bool sourceEditing: false
    property string receipt: ""
    property int receiptRevision: -1
    property string guide: ""
    property int segmentCount: 0
    property bool wasEditing: false
    property string category: ""
    property var hit: ({})
    property point mark: Qt.point(-1,-1)
    readonly property var interaction: App.authoring.curveInteraction
    readonly property string selection: App.selection.selectedId
    readonly property string reason: App.authoring.state.split_reason || ""
    readonly property bool available: !reason && !!selection && !App.selection.selectedData.readonly &&
        !!App.selection.selectedData.pickable && !App.runtime.state.waiting && !App.runtime.state.unpickable_categories.includes("curves")
    readonly property string targetBody: App.authoring.state.split_target || ""
    readonly property var targetRow: { const selected = App.selection.selectedId, revision = App.runtime.state.revision; return App.selection.objectRecord(targetBody) }
    readonly property string blocker: reason || (!targetRow.pickable || targetRow.readonly ? "Select an editable, pickable body." :
        App.runtime.state.unpickable_categories.includes("curves") ? "Unlock curve picking in Workspace to split this guide." : "")
    readonly property bool canStart: !!targetBody && !blocker && !App.runtime.state.waiting && !App.selection.selectedData.readonly
    function startFromSelection() {
        if (!canStart) return
        if (targetBody !== selection) {
            sourceSelection = selection
            sourceEditing = App.authoring.state.editing
            App.selection.select(targetBody)
        }
        start()
    }
    onSelectionChanged: if (owner && owner !== selection) stop(false)
    onAvailableChanged: if (!available && owner) stop(true)
    visible: !!owner
    enabled: visible && !viewport.keyboard.blocked && !viewport.comparisonBefore
    acceptedButtons: Qt.LeftButton; hoverEnabled: true; cursorShape: Qt.CrossCursor
    function start() {
        if (!available || owner) return
        const curve = App.authoring.state.curves[0]
        wasEditing = App.authoring.state.editing
        category = App.authoring.state.category
        owner = selection; guide = curve.id; segmentCount = curve.points.length - 1
        if (category !== "CURVE") App.authoring.setCategory("CURVE")
        if (!wasEditing) App.authoring.setEditing(true)
        viewport.forceActiveFocus()
    }
    function stop(restore) {
        const same = owner && owner === selection
        const source = sourceSelection
        sourceSelection = ""; owner = ""; hit = ({}); mark = Qt.point(-1,-1)
        if (restore && same) {
            if (!wasEditing) App.authoring.setEditing(false)
            if (category !== App.authoring.state.category) App.authoring.setCategory(category)
            if (source) { App.selection.select(source); if (sourceEditing) App.authoring.setEditing(true) }
        }
    }
    function findHit(x,y) {
        const ray = viewport.worldRay(x,y)
        const p = interaction.splitPreview(ray.origin,ray.direction)
        if (!p.position || p.curve !== guide || !viewport.pointInFront(p.position)) return ({})
        const screen = viewport.projectPoint(...p.position)
        if (Math.hypot(x-screen.x,y-screen.y) > 10) return ({})
        if ((p.segment === 0 && p.parameter <= 0.0001) || (p.segment === segmentCount-1 && p.parameter >= 0.9999)) return ({})
        mark = screen
        return p
    }
    function cut(segment,parameter) {
        if (enabled && interaction.splitBody(owner,guide,segment,parameter)) {
            receipt = App.selection.selectedId
            receiptRevision = App.runtime.state.revision
            stop(false)
            viewport.forceActiveFocus()
        }
    }
    onPositionChanged: mouse => hit = findHit(mouse.x,mouse.y)
    onExited: hit = ({})
    onClicked: mouse => { hit = findHit(mouse.x,mouse.y); if (hit.curve) cut(hit.segment,hit.parameter) }
    onWheel: event => event.accepted = false
    Connections {
        target: knife.viewport
        function onCameraStateChanged() { knife.hit = ({}) }
        function onDistanceChanged() { knife.hit = ({}) }
    }
    Rectangle {
        visible: !!knife.hit.curve
        x: knife.mark.x - width/2; y: knife.mark.y - height/2
        width: 4; height: 22; rotation: 36; radius: 1; color: Theme.accent; border.color: Theme.background
    }
}
