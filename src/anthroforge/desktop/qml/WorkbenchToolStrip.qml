import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: strip
    objectName: "activeToolStrip"
    required property var tissue
    required property var keyboard
    required property var viewport
    readonly property var editor: App.authoring.state
    readonly property bool editable: !!editor.id && !!editor.component_editing && !App.selection.selectedData.readonly && !App.runtime.state.waiting
    readonly property bool hasTools: editable && (!!editor.primitive || !!editor.standalone || editor.kind === "LATTICE")
    readonly property var tool: App.drawingTools
    readonly property var drawing: tool.state
    property real calibrationDistance: 1
    readonly property var ruler: App.inspectionTools.state
    readonly property bool placing: ["POINTS", "BRANCH"].includes(drawing.mode)
    readonly property bool painting: drawing.mode === "GUIDE_PAINT"
    readonly property bool canFinish: placing ? drawing.can_finish : painting && !!drawing.guide?.ready
    readonly property var move: App.skinPanel.state.move || ({})
    readonly property string mode: drawing.mode || selectionMode()
    function selectionMode() {
        if (move.phase && move.phase !== "idle") return "LAYER_MOVE"
        if (viewport.splitTool.owner) return "SPLIT"
        if (viewport.anchorMode) return "ANCHOR"
        if (viewport.insertPointTool) return "INSERT"
        if (App.imageTools.state.active) return "CALIBRATE"
        if (App.tissuePainting.state.active) return "WEIGHTS"
        if (App.selection.selectedData.is_tissue && tissue.previewEditor.editing) return "INFLATION"
        if (App.selection.selectedData.is_tissue && tissue.fieldEditor.editing) return "FIELD"
        if (App.placementInspection.state.active) return "PLACEMENT"
        if (App.tissueInspection.state.active) return "TISSUE_POINT"
        if (ruler.active) return "RULER"
        if (viewport.transformGesture) return "TRANSFORM"
        return editor.editing ? "EDIT" : ""
    }
    readonly property bool splitComplete: !!viewport.splitTool.receipt && viewport.splitTool.receipt === App.selection.selectedId && viewport.splitTool.receiptRevision === App.runtime.state.revision
    property var pending: null
    property bool created: false
    readonly property bool sideBySide: !pending && (!mode || width >= 640)
    readonly property bool activeMode: !!mode || !!pending
    color: Theme.header; border.color: pending ? Theme.accent : Theme.border
    radius: 0; implicitHeight: Math.max(58, (activeMode ? layout.implicitHeight : selectionTools.implicitHeight) + 2 * Theme.inset)

    function editSelection() {
        if (editor.curves?.length) App.authoring.setCategory("CURVE")
        App.authoring.setEditing(true)
        viewport.forceActiveFocus()
    }
    function beginDrawing(mode) {
        request(() => {
            tool.begin(mode)
            viewport.forceActiveFocus()
        })
    }
    function request(action) {
        if (pending) return;
        if (viewport.splitTool.owner) viewport.splitTool.stop(true);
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
        if (mode === "INFLATION") return "Preview inflation · " + (App.selection.selectedData.name || "")
        if (mode === "FIELD") return "Edit weights · " + tissue.fieldEditor.focused
        if (mode === "LAYER_MOVE") return "Move tissue"
        if (mode === "PLACEMENT") return "Inspect placement"
        if (mode === "TISSUE_POINT") return "Inspect tissue point"
        if (mode === "SPLIT") return "Split body"
        if (mode === "ANCHOR") return "Pick anchor"
        if (mode === "INSERT") return "Insert curve point"
        if (mode === "CALIBRATE") return "Calibrate image"
        if (mode === "WEIGHTS") return "Paint " + (App.tissuePainting.state.name || "weights")
        return gestureTitle()
    }
    function gestureTitle() {
        if (mode === "EDIT") return editor.kind === "LATTICE" ? "Edit cage points" : editor.category === "BASE" ? "Edit base vertices" : "Edit guide points";
        if (mode === "TRANSFORM") return viewport.transformGesture;
        return ({POINTS:"Place curve points", BRANCH:"Branch from curve", DRAW:"Draw freehand curve",
                 CURSOR:"Place 3D cursor", GUIDE_PAINT:"Paint muscle boundary", GUIDE_INTERIOR:"Pick surface interior",
                 RULER:"Ruler"})[mode] || "Curve created";
    }
    function instruction() {
        if (mode === "INFLATION") return tissue.previewEditor.preview.error || DisplayNames.label(tissue.previewEditor.preview.state)
        if (mode === "FIELD") return "Select vertices to set their weight."
        if (mode === "SPLIT") return "Click the guide where the two bodies should meet."
        if (mode === "LAYER_MOVE") return move.error || ({rebuilding:"Building the destination layer.",awaiting_place:"Ready to place the tissue.",placing:"Evaluating placement.",review:"Review the placement in the viewport."})[move.phase] || move.phase
        if (["PLACEMENT","TISSUE_POINT"].includes(mode)) return "Click the surface to inspect a point."
        if (mode === "ANCHOR") return "Pick a " + (viewport.anchorMode === "FACE_CENTER" ? "face" : "vertex") + " on the child."
        if (mode === "WEIGHTS") return brushSummary()
        if (pending) return "Choose what to do before switching tools.";
        if (placing && canFinish) return "Add another point or finish the curve.";
        if (placing && drawing.count) return "Click to place another point.";
        if (placing) return mode === "BRANCH" ? "Click a curve control point to start the branch." : "Click to place the first point.";
        return gestureInstruction()
    }
    function brushSummary() {
        const brush = App.tissuePainting.state
        if (brush.pending) return "Finishing stroke…"
        return "Weight " + brush.weight + " · " + brush.radius + " px" + (brush.through ? " · Paint through" : "")
    }
    function gestureInstruction() {
        if (mode === "CALIBRATE") return ["Pick the first image landmark.", "Pick the second image landmark.", "Enter the distance between the landmarks."][App.imageTools.state.points.length]
        if (mode === "INSERT") return "Click the guide where you want to add a control point."
        if (mode === "DRAW") return created ? "Curve created. Draw another or choose Done." : "Drag on the canvas. Release to create a curve.";
        if (mode === "CURSOR") return "Click a surface to place the 3D cursor.";
        if (mode === "RULER") return ruler.start.entity ? "Pick the second surface point." : "Pick the first surface point or choose Done.";
        if (mode === "TRANSFORM") return viewport.transformPrompt;
        if (mode === "EDIT") return editor.kind === "LATTICE" ? "Select or drag cage points." : editor.category === "BASE" ? "Select base vertices for a Hook." : "Select or drag a control point.";
        if (mode === "GUIDE_PAINT" || mode === "GUIDE_INTERIOR") return viewport.guidePrompt;
        return "";
    }
    onModeChanged: if (!drawing.active) pending = null
    Connections {
        target: strip.tool
        function onCurveCreated() { strip.created = true; receiptTimer.restart(); }
    }
    Timer { id: receiptTimer; interval: 3400; onTriggered: strip.created = false }
    SelectionTools {
        id: selectionTools; strip: strip; visible: !strip.activeMode
        anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
        anchors.leftMargin: 18; anchors.rightMargin: 18
    }
    GridLayout {
        id: layout; visible: strip.activeMode
        anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
        anchors.margins: Theme.gap; anchors.leftMargin: Theme.inset; anchors.rightMargin: 18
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
            Layout.fillWidth: true
            Layout.preferredWidth: strip.sideBySide ? Math.floor(layout.width * 0.62) : layout.width
            Layout.maximumWidth: strip.sideBySide ? Math.floor(layout.width * 0.64) : layout.width
            Layout.alignment: Qt.AlignVCenter | Qt.AlignRight
            spacing: 5
            visible: !!strip.mode || strip.hasTools || strip.splitComplete
            NumericSetting {
                visible: strip.mode === "CALIBRATE" && App.imageTools.state.points.length === 2
                width: 185; label: "Distance"; length: true; live: false; value: strip.calibrationDistance
                onEdited: value => strip.calibrationDistance = value
            }
            UiButton { visible: strip.mode === "CALIBRATE"; text: "Calibrate"; primary: true; enabled: App.imageTools.state.points.length === 2 && strip.calibrationDistance > 0; onClicked: App.imageTools.accept(strip.calibrationDistance) }
            UiButton { visible: strip.mode === "CALIBRATE"; text: "Cancel"; onClicked: App.imageTools.cancel() }
            UiButton {
                visible: strip.mode === "EDIT" && strip.editor.primitive?.kind === "BODY"
                text: strip.editor.category === "BASE" ? "Edit guide points" : "Edit base vertices"
                onClicked: App.authoring.setCategory(strip.editor.category === "BASE" ? "CURVE" : "BASE")
            }
            CurvePointTools { viewport: strip.viewport; visible: strip.mode === "EDIT" && strip.editor.category === "CURVE" && !!strip.editor.curves?.length }
            SplitAction { objectName: "editSplitTool"; knife: strip.viewport.splitTool; visible: strip.mode === "EDIT" && (strip.editor.primitive?.kind === "BODY" || !!strip.editor.standalone) }
            UiButton { text: "Cancel"; visible: strip.mode === "INSERT"; onClicked: { strip.viewport.insertPointTool = false; strip.viewport.forceActiveFocus() } }
            UiButton {
                text: "Options…"; visible: !strip.pending && (["DRAW","POINTS","BRANCH","CURSOR","SPLIT","WEIGHTS","LAYER_MOVE"].includes(strip.mode))
                onClicked: { options.open(); options.forceActiveFocus() }
            }
            UiButton { visible: strip.mode === "SPLIT"; text: "Cancel"; onClicked: { strip.viewport.splitTool.stop(true); strip.viewport.forceActiveFocus() } }
            UiButton { visible: strip.mode === "ANCHOR"; text: "Cancel"; onClicked: { strip.viewport.anchorMode = ""; strip.viewport.forceActiveFocus() } }
            UiButton { objectName: "tissuePreviewAccept"; visible: strip.mode === "INFLATION"; text: "Accept"; primary: true; enabled: strip.tissue.previewEditor.preview.state === "ready"; onClicked: strip.tissue.previewEditor.accept() }
            UiButton { objectName: "tissuePreviewCancel"; visible: strip.mode === "INFLATION"; text: "Cancel"; onClicked: strip.tissue.previewEditor.cancel() }
            NumericSetting {
                objectName: "tissueFieldWeight"; width: 198; visible: strip.mode === "FIELD"; label: "Point weight"
                mixed: strip.tissue.fieldEditor.mixedWeights; value: strip.tissue.fieldEditor.selectedWeight
                minimum: 0; maximum: 1; enabled: strip.tissue.fieldEditor.selection.length > 0
                onEdited: value => App.authoring.assignTissueWeight(value)
            }
            UiButton { visible: strip.mode === "FIELD"; text: "Select all"; onClicked: App.authoring.selectAllComponents(true) }
            UiButton { visible: strip.mode === "FIELD"; text: "Clear"; onClicked: App.authoring.selectAllComponents(false) }
            UiButton { visible: strip.mode === "FIELD"; text: "Finish editing"; onClicked: App.authoring.setEditing(false) }
            UiButton { visible: strip.mode === "PLACEMENT"; text: "Done"; onClicked: App.placementInspection.toggle() }
            UiButton { visible: strip.mode === "TISSUE_POINT"; text: "Done"; onClicked: App.tissueInspection.explain() }
            UiButton { visible: strip.mode === "LAYER_MOVE"; text: "Place"; enabled: ["awaiting_place","placement_failed","review"].includes(strip.move.phase); onClicked: App.runtime.run("guide.move.place",{corrections:options.corrections}) }
            UiButton { visible: strip.mode === "LAYER_MOVE" && strip.move.phase === "review"; text: "Confirm placement"; primary: true; onClicked: App.runtime.run("guide.move.commit",{}) }
            UiButton { visible: strip.mode === "LAYER_MOVE"; text: "Cancel move"; onClicked: App.runtime.run("guide.move.cancel",{}) }
            UiButton { visible: strip.mode === "WEIGHTS"; text: "Finish painting"; onClicked: App.tissuePainting.cancel() }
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
            UiButton { visible: strip.mode === "EDIT"; text: "Finish editing"; objectName: "finishComponentEdit"; primary: true; onClicked: App.authoring.setEditing(false) }
            UiButton { visible: strip.mode === "TRANSFORM" && strip.viewport.modalTransforming; text: "Apply"; primary: true; onClicked: strip.viewport.confirmTransform() }
        }
    }
    ToolOptions {
        id: options; keyboard: strip.keyboard; viewport: strip.viewport; mode: strip.mode
        x: Math.max(0,strip.width-width); y: -height - Theme.gap
    }
}
