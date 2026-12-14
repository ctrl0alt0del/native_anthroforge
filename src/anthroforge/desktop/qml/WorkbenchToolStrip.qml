import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: strip
    objectName: "activeToolStrip"
    required property var tissue
    required property bool showSelectionTools
    required property var keyboard
    required property var viewport
    readonly property var editor: App.authoring.state
    readonly property bool editable: !!editor.id && !!editor.component_editing && !App.selection.selectedData.readonly && !App.runtime.state.waiting
    readonly property bool hasTools: editable && (!!editor.primitive || !!editor.standalone)
    readonly property var tool: App.drawingTools
    readonly property var drawing: tool.state
    readonly property var muscle: drawing.muscle || ({})
    readonly property var paintingInfo: muscle.paintings?.find(p => p.id === muscle.active)
    property real calibrationDistance: 1
    readonly property var ruler: App.inspectionTools.state
    readonly property bool placing: ["POINTS", "BRANCH"].includes(drawing.mode)
    readonly property bool painting: drawing.mode === "GUIDE_PAINT"
    readonly property bool canFinish: placing ? drawing.can_finish : painting && !!drawing.guide?.ready
    readonly property var move: App.skinPanel.state.move || ({})
    readonly property string mode: drawing.mode || selectionMode()
    function selectionMode() {
        if (move.phase && move.phase !== "idle") return "LAYER_MOVE"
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
    property var pending: null
    property bool created: false
    readonly property bool sideBySide: !pending && (!mode || width >= 640)
    readonly property bool stageSwitchAvailable: !pending && (!mode || drawing.active || ["EDIT","INSERT","RULER"].includes(mode))
    readonly property bool activeMode: !!mode || !!pending
    readonly property bool pointEditing: mode === "EDIT" && !pending
    visible: activeMode || (showSelectionTools && selectionTools.hasActions)
    color: Theme.chrome
    Rectangle { anchors.top: parent.top; width: parent.width; height: 1; color: strip.pending ? Theme.accent : Theme.divider }
    implicitHeight: (pointEditing ? editRow.implicitHeight : activeMode ? layout.implicitHeight : selectionTools.implicitHeight) + 2 * Theme.gap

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
        if ((placing || painting) && drawing.count > 0) {
            pending = action;
            return;
        }
        if (drawing.active) tool.cancel();
        action();
    }
    function requestStage(action) {
        if (!stageSwitchAvailable) return
        request(() => {
            viewport.insertPointTool = false
            if (editor.editing) App.authoring.setEditing(false)
            if (ruler.active) App.inspectionTools.cancel()
            action()
        })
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
        if (mode === "INSERT") return "Insert curve point"
        if (mode === "CALIBRATE") return "Calibrate image"
        if (mode === "WEIGHTS") return "Paint " + (App.tissuePainting.state.name || "weights")
        return gestureTitle()
    }
    function gestureTitle() {
        if (mode === "MUSCLE_PAINT") return muscle.name || "Muscle Paint"
        if (mode === "EDIT") return "Edit guide points";
        if (mode === "TRANSFORM") return viewport.transformGesture;
        return ({POINTS:"Place curve points", BRANCH:"Branch from curve", DRAW:"Draw freehand curve",
                 CURSOR:"Place 3D cursor", GUIDE_PAINT:"Paint muscle boundary", GUIDE_INTERIOR:"Pick surface interior",
                 RULER:"Ruler"})[mode] || "Curve created";
    }
    function instruction() {
        if (mode === "INFLATION") return tissue.previewEditor.preview.error || DisplayNames.label(tissue.previewEditor.preview.state)
        if (mode === "MUSCLE_PAINT") return muscleInstruction()
        if (mode === "FIELD") return "Select vertices to set their weight."
        if (mode === "LAYER_MOVE") return move.error || ({rebuilding:"Building the destination layer.",awaiting_place:"Ready to place the tissue.",placing:"Evaluating placement.",review:"Review the placement in the viewport."})[move.phase] || move.phase
        if (["PLACEMENT","TISSUE_POINT"].includes(mode)) return "Click the surface to inspect a point."
        if (mode === "WEIGHTS") return brushSummary()
        if (pending) return "Choose what to do before switching tools.";
        if (placing && canFinish) return "Add another point or finish the curve.";
        if (placing && drawing.count) return "Click to place another point.";
        if (placing) return mode === "BRANCH" ? "Click a curve control point to start the branch." : "Click to place the first point.";
        return gestureInstruction()
    }
    function muscleInstruction() {
        if (muscle.pending) return "Working on the drawing layer…"
        if (muscle.error || muscle.correction) return muscle.error || muscle.correction
        if (!muscle.active) return "Choose or start a painting."
        const mode = muscle.options.mode
        if (!muscle.strokes.length) return "Drag on the guide to paint a direction."
        if (["start","end"].includes(mode)) return "Drag from the selected end along the guide."
        if (muscle.findings.some(row => row.missed)) return "Review sampled errors in Membrane fit."
        if (!muscle.membrane) return "Refine the strokes or generate the Membrane."
        return muscle.changed ? "Update the Membrane to apply your edits." : "Edit the painting or create Tissue."
    }
    function muscleSummary() {
        if (!paintingInfo) return ""
        const options = muscle.options
        const width = Number((options.width / App.runtime.state.unit_factor).toPrecision(4))
        const brush = muscle.labels[options.mode] + " · " + width + " " + App.runtime.state.display_units
        const count = muscle.membrane ? " · " + muscle.count + " Fibers" : ""
        return "Layer " + paintingInfo.number + " · " + brush + count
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
        if (mode === "EDIT") return App.authoring.selectedComponent.point ? "Drag the selected point to move it." : "Select or drag a control point.";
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
        anchors.leftMargin: 18; anchors.rightMargin: Theme.inset
    }
    RowLayout {
        id: editRow; visible: strip.pointEditing
        anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
        anchors.leftMargin: Theme.inset; anchors.rightMargin: Theme.inset; spacing: 4
        CurvePointTools {
            viewport: strip.viewport; visible: strip.editor.category === "CURVE" && !!strip.editor.curves?.length
        }
        ToolDivider { visible: strip.editor.category === "CURVE" && !!strip.editor.curves?.length }
        Label {
            Layout.fillWidth: true; Layout.leftMargin: Theme.inset; color: Theme.muted; elide: Text.ElideRight
            text: strip.gestureInstruction()
        }
        ToolIcon {
            text: "Finish editing"; objectName: "finishComponentEdit"; glyph: "done"
            onClicked: App.authoring.setEditing(false)
        }
    }
    GridLayout {
        id: layout; visible: strip.activeMode && !strip.pointEditing
        anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
        anchors.margins: Theme.gap; anchors.leftMargin: Theme.inset; anchors.rightMargin: 18
        columns: strip.sideBySide ? 2 : 1; rowSpacing: Theme.gap; columnSpacing: Theme.inset
        ColumnLayout {
            Layout.fillWidth: true; spacing: 2
            RowLayout {
                Layout.fillWidth: true; spacing: Theme.gap
                Label {
                    text: strip.title()
                    font.pixelSize: 13
                    font.weight: Font.DemiBold
                    color: Theme.text
                    Layout.minimumWidth: 0
                    elide: strip.mode === "MUSCLE_PAINT" ? Text.ElideRight : Text.ElideNone
                    wrapMode: strip.mode === "MUSCLE_PAINT" ? Text.NoWrap : Text.Wrap
                    ToolTip.visible: truncated && (titleHover.hovered || activeFocus)
                    ToolTip.text: text
                    activeFocusOnTab: truncated
                    HoverHandler { id: titleHover }
                }
                Label {
                    visible: strip.mode === "MUSCLE_PAINT" && !!text
                    text: strip.muscleSummary()
                    color: Theme.muted
                }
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
            spacing: Theme.compactGap
            visible: !!strip.mode || strip.hasTools
            NumericSetting {
                visible: strip.mode === "CALIBRATE" && App.imageTools.state.points.length === 2
                width: 185; label: "Distance"; length: true; live: false; value: strip.calibrationDistance
                onEdited: value => strip.calibrationDistance = value
            }
            UiButton {
                objectName: "fitPaintedMembrane"
                visible: strip.mode === "MUSCLE_PAINT"
                primary: !strip.muscle.pending
                enabled: !!strip.muscle.active && (strip.muscle.pending
                    || (!!strip.muscle.strokes?.length && !strip.muscle.correction))
                text: strip.muscle.pending ? "Cancel work" : strip.muscle.membrane ? "Update Membrane" : "Generate Membrane"
                onClicked: strip.tool.finish()
            }
            UiButton {
                objectName: "createPaintedTissue"
                visible: strip.mode === "MUSCLE_PAINT" && !!strip.muscle.membrane
                enabled: !strip.muscle.pending && !strip.muscle.changed
                text: "Create Tissue"
                onClicked: strip.tool.muscleAction("tissue", {})
            }
            ToolIcon {
                objectName: "exitMusclePaint"
                visible: strip.mode === "MUSCLE_PAINT"
                text: "Exit Muscle Paint"
                hint: "Keep the draft in this session."
                glyph: "close"
                onClicked: strip.tool.cancel()
            }
            ToolIcon { visible: strip.mode === "CALIBRATE"; text: "Calibrate"; enabled: App.imageTools.state.points.length === 2 && strip.calibrationDistance > 0; glyph: "ruler"; onClicked: App.imageTools.accept(strip.calibrationDistance) }
            ToolIcon { visible: strip.mode === "CALIBRATE"; text: "Cancel"; glyph: "close"; onClicked: App.imageTools.cancel() }
            ToolIcon { text: "Cancel"; visible: strip.mode === "INSERT"; glyph: "close"; onClicked: { strip.viewport.insertPointTool = false; strip.viewport.forceActiveFocus() } }
            ToolIcon {
                text: "Options…"; visible: !strip.pending && (["DRAW","POINTS","BRANCH","CURSOR","WEIGHTS","LAYER_MOVE"].includes(strip.mode))
                glyph: "sliders"; onClicked: { options.open(); options.forceActiveFocus() }
            }
            ToolIcon { objectName: "tissuePreviewAccept"; visible: strip.mode === "INFLATION"; text: "Accept"; enabled: strip.tissue.previewEditor.preview.state === "ready"; glyph: "done"; onClicked: strip.tissue.previewEditor.accept() }
            ToolIcon { objectName: "tissuePreviewCancel"; visible: strip.mode === "INFLATION"; text: "Cancel"; glyph: "close"; onClicked: strip.tissue.previewEditor.cancel() }
            NumericSetting {
                objectName: "tissueFieldWeight"; width: 198; visible: strip.mode === "FIELD" && strip.tissue.fieldEditor.selection.length > 0; label: "Point weight"
                mixed: strip.tissue.fieldEditor.mixedWeights; value: strip.tissue.fieldEditor.selectedWeight
                minimum: 0; maximum: 1; enabled: strip.tissue.fieldEditor.selection.length > 0
                onEdited: value => App.authoring.assignTissueWeight(value)
            }
            ToolIcon { visible: strip.mode === "FIELD"; text: "Select all"; glyph: "grid"; onClicked: App.authoring.selectAllComponents(true) }
            ToolIcon { visible: strip.mode === "FIELD" && strip.tissue.fieldEditor.selection.length > 0; text: "Clear"; glyph: "close"; onClicked: App.authoring.selectAllComponents(false) }
            ToolIcon { visible: strip.mode === "FIELD"; text: "Finish editing"; glyph: "done"; onClicked: App.authoring.setEditing(false) }
            ToolIcon { visible: strip.mode === "PLACEMENT"; text: "Done"; glyph: "done"; onClicked: App.placementInspection.toggle() }
            ToolIcon { visible: strip.mode === "TISSUE_POINT"; text: "Done"; glyph: "done"; onClicked: App.tissueInspection.explain() }
            ToolIcon { visible: strip.mode === "LAYER_MOVE"; text: "Place"; enabled: ["awaiting_place","placement_failed","review"].includes(strip.move.phase); glyph: "target"; onClicked: App.runtime.run("guide.move.place",{corrections:options.corrections}) }
            ToolIcon { visible: strip.mode === "LAYER_MOVE" && strip.move.phase === "review"; text: "Confirm placement"; glyph: "done"; onClicked: App.runtime.run("guide.move.commit",{}) }
            ToolIcon { visible: strip.mode === "LAYER_MOVE"; text: "Cancel move"; glyph: "close"; onClicked: App.runtime.run("guide.move.cancel",{}) }
            ToolIcon { visible: strip.mode === "WEIGHTS"; text: "Finish painting"; glyph: "done"; onClicked: App.tissuePainting.cancel() }
            UiButton { visible: !!strip.pending; objectName: "finishAndSwitch"; text: "Finish and switch"; enabled: strip.canFinish; onClicked: strip.resolveSwitch(true) }
            UiButton { visible: !!strip.pending; objectName: "discardAndSwitch"; text: "Discard and switch"; onClicked: strip.resolveSwitch(false) }
            UiButton { visible: !!strip.pending; objectName: "keepEditingDraft"; text: "Keep editing"; primary: true; onClicked: strip.keepEditing() }
            ToolIcon { visible: !strip.pending && strip.placing && strip.drawing.count > 0; objectName: "removeLastDraftPoint"; text: "Remove last point"; flatStyle: true; glyph: "point-remove"; onClicked: strip.tool.removeLast() }
            ToolIcon { visible: !strip.pending && ["POINTS","BRANCH","CURSOR","GUIDE_PAINT","GUIDE_INTERIOR","TRANSFORM"].includes(strip.mode); text: "Cancel"; flatStyle: true; glyph: "close"; onClicked: strip.mode === "TRANSFORM" ? strip.viewport.cancelTransform() : strip.tool.cancel() }
            ToolIcon { visible: !strip.pending && strip.placing; objectName: "finishCurveDraft"; text: "Finish curve"; enabled: strip.canFinish; glyph: "done"; onClicked: strip.tool.finish() }
            ToolIcon {
                visible: !strip.pending && strip.painting && !strip.drawing.choosing_interior
                text: strip.canFinish || strip.drawing.guide_pending ? "Create tissue" : "Pick interior"; primary: true
                enabled: !App.runtime.state.waiting && (strip.canFinish || (strip.drawing.boundary_ready && !strip.drawing.guide_pending))
                glyph: "patch"; onClicked: strip.canFinish ? strip.tool.finish() : strip.tool.pickGuideInterior()
            }
            ToolIcon { visible: !strip.pending && strip.mode === "DRAW"; text: "Done"; glyph: "done"; onClicked: strip.tool.cancel() }
            ToolIcon { visible: strip.mode === "RULER"; text: "Done"; glyph: "done"; onClicked: App.inspectionTools.cancel() }
            ToolIcon { visible: strip.mode === "TRANSFORM" && strip.viewport.modalTransforming; text: "Apply"; glyph: "done"; onClicked: strip.viewport.confirmTransform() }
        }
    }
    ToolOptions {
        id: options; keyboard: strip.keyboard; viewport: strip.viewport; mode: strip.mode
        x: Math.max(0,strip.width-width); y: -height - Theme.gap
    }
}
