import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: strip
    objectName: "activeToolStrip"
    required property var viewport
    readonly property var tool: App.drawingTools
    readonly property var drawing: tool.state
    readonly property var ruler: App.inspectionTools.state
    readonly property bool placing: ["POINTS", "BRANCH"].includes(drawing.mode)
    readonly property bool painting: drawing.mode === "GUIDE_PAINT"
    readonly property bool canFinish: placing ? drawing.can_finish : painting && !!drawing.guide?.ready
    readonly property string mode: drawing.mode || (ruler.active ? "RULER" : viewport.transformGesture ? "TRANSFORM" : App.authoring.state.editing ? "EDIT" : "")
    property var pending: null
    property bool created: false
    readonly property bool sideBySide: !!mode && width >= 640
    visible: !!mode || created
    color: Theme.panel; border.color: pending ? Theme.accent : Theme.border
    radius: Theme.radius + 3; implicitHeight: layout.implicitHeight + 2 * Theme.gap

    function request(action) {
        if (pending) return;
        if ((placing || painting) && drawing.count > 0) {
            pending = action;
            return;
        }
        if (drawing.active) tool.cancel();
        action();
    }
    function resolveSwitch(finishFirst) {
        if (!pending) return;
        const next = pending;
        if (finishFirst && !tool.finishDraft()) return;
        if (!finishFirst) tool.cancel();
        pending = null;
        next();
    }
    function keepEditing() { pending = null; viewport.forceActiveFocus(); }
    function title() {
        if (pending) return painting ? "Unfinished boundary" : drawing.count + (drawing.count === 1 ? " unfinished point" : " unfinished points");
        if (mode === "EDIT") return App.authoring.state.standalone ? "Edit curve" : "Edit primitive";
        if (mode === "TRANSFORM") return viewport.transformGesture;
        return ({POINTS:"Place curve points", BRANCH:"Branch from curve", DRAW:"Draw freehand curve",
                 CURSOR:"Place 3D cursor", GUIDE_PAINT:"Paint muscle boundary", GUIDE_INTERIOR:"Pick surface interior",
                 RULER:"Ruler"})[mode] || "Curve created";
    }
    function instruction() {
        if (pending) return "Choose what to do before switching tools.";
        if (placing && canFinish) return "Add another point or finish the curve.";
        if (placing && drawing.count) return "Click to place another point.";
        if (placing) return mode === "BRANCH" ? "Click a curve control point to start the branch." : "Click to place the first point.";
        if (mode === "DRAW") return created ? "Curve created. Draw another or choose Done." : "Drag on the canvas. Release to create a curve.";
        if (mode === "CURSOR") return "Click a surface to place the 3D cursor.";
        if (mode === "RULER") return ruler.start.entity ? "Pick the second surface point." : "Pick the first surface point or choose Done.";
        if (mode === "TRANSFORM") return viewport.transformPrompt;
        if (mode === "EDIT") return (App.selection.selectedData.name || "") + " · Select or drag a control point.";
        if (mode === "GUIDE_PAINT" || mode === "GUIDE_INTERIOR") return viewport.guidePrompt;
        return "";
    }
    onModeChanged: if (!drawing.active) pending = null
    Connections {
        target: strip.tool
        function onCurveCreated() { strip.created = true; receiptTimer.restart(); }
    }
    Timer { id: receiptTimer; interval: 3400; onTriggered: strip.created = false }
    GridLayout {
        id: layout
        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
        anchors.margins: Theme.gap; anchors.leftMargin: Theme.inset; anchors.rightMargin: Theme.inset
        columns: strip.sideBySide ? 2 : 1; rowSpacing: Theme.gap; columnSpacing: Theme.inset
        ColumnLayout {
            Layout.fillWidth: true; spacing: 2
            RowLayout {
                Layout.fillWidth: true; spacing: Theme.gap
                Label { text: strip.title(); font.pixelSize: 13; font.weight: Font.DemiBold; color: Theme.text; wrapMode: Text.Wrap }
                Label { visible: strip.placing && !strip.pending; text: strip.drawing.count + (strip.drawing.count === 1 ? " point" : " points"); color: Theme.accent }
                Item { Layout.fillWidth: true }
            }
            Label { visible: !!text; text: strip.instruction(); color: Theme.muted; Layout.fillWidth: true; wrapMode: Text.Wrap }
        }
        Flow {
            Layout.fillWidth: !strip.sideBySide
            Layout.maximumWidth: strip.sideBySide ? Math.floor(layout.width * 0.6) : layout.width
            Layout.alignment: Qt.AlignVCenter | Qt.AlignRight
            spacing: 5
            visible: !!strip.mode
            UiButton { visible: !!strip.pending; objectName: "finishAndSwitch"; text: "Finish and switch"; enabled: strip.canFinish; onClicked: strip.resolveSwitch(true) }
            UiButton { visible: !!strip.pending; objectName: "discardAndSwitch"; text: "Discard and switch"; onClicked: strip.resolveSwitch(false) }
            UiButton { visible: !!strip.pending; objectName: "keepEditingDraft"; text: "Keep editing"; primary: true; onClicked: strip.keepEditing() }
            UiButton { visible: !strip.pending && strip.placing && strip.drawing.count > 0; objectName: "removeLastDraftPoint"; text: "Remove last point"; flatStyle: true; onClicked: strip.tool.removeLast() }
            UiButton { visible: !strip.pending && ["POINTS","BRANCH","CURSOR","GUIDE_PAINT","GUIDE_INTERIOR","TRANSFORM"].includes(strip.mode); text: "Cancel"; flatStyle: true; onClicked: strip.mode === "TRANSFORM" ? strip.viewport.cancelTransform() : strip.tool.cancel() }
            UiButton { visible: !strip.pending && strip.placing; objectName: "finishCurveDraft"; text: "Finish curve"; primary: true; enabled: strip.canFinish; onClicked: strip.tool.finish() }
            UiButton {
                visible: !strip.pending && strip.painting && !strip.drawing.choosing_interior
                text: strip.canFinish || strip.drawing.guide_pending ? "Create tissue" : "Pick interior"; primary: true
                enabled: !App.runtime.state.waiting && (strip.canFinish || (strip.drawing.boundary_ready && !strip.drawing.guide_pending))
                onClicked: strip.canFinish ? strip.tool.finish() : strip.tool.pickGuideInterior()
            }
            UiButton { visible: !strip.pending && strip.mode === "DRAW"; text: "Done"; primary: true; onClicked: strip.tool.cancel() }
            UiButton { visible: strip.mode === "RULER"; text: "Done"; primary: true; onClicked: App.inspectionTools.cancel() }
            UiButton { visible: strip.mode === "EDIT"; text: "Finish editing"; onClicked: App.authoring.setEditing(false) }
            UiButton { visible: strip.mode === "TRANSFORM" && strip.viewport.modalTransforming; text: "Apply"; primary: true; onClicked: strip.viewport.confirmTransform() }
        }
    }
}
