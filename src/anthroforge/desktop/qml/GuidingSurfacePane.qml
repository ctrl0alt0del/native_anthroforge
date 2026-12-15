import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiScrollView {
    id: pane
    required property bool tissueStage
    readonly property var state: App.skinPanel.state
    readonly property var tool: App.drawingTools.state
    property string lastGuideMode: ""
    readonly property var paintEntry: tool.muscle_entry
    onVisibleChanged: if (!visible && paintEntry?.pending) App.drawingTools.dismissPaintEntry()
    onTissueStageChanged: if (!tissueStage && paintEntry?.pending) App.drawingTools.dismissPaintEntry()
    contentWidth: availableWidth
    function revealSection(item) {
        if (!item.visible) return
        const top = item.mapToItem(contentItem.contentItem, 0, 0).y
        contentItem.contentY = Math.max(0, Math.min(top, contentHeight - availableHeight))
    }
    function editContributor() {
        guideSettings.expanded = true
        guideSettings.choice = "Contributor"
        contributor.expanded = true
        Qt.callLater(() => revealSection(contributor))
    }
    onToolChanged: {
        if (lastGuideMode && !tool.guide_active && visible) {
            const entry = lastGuideMode === "MUSCLE_PAINT" ? muscleAction : lastGuideMode === "GUIDE_PAINT" ? paintAction : surfaceAction
            entry.forceActiveFocus()
        }
        lastGuideMode = tool.guide_active ? tool.mode : ""
    }
    function configure(key, value) {
        const values = {};
        values[key] = value;
        App.runtime.run("guide.configure", {values: values});
    }
    ColumnLayout {
        width: pane.availableWidth
        spacing: Theme.gap * 2
        MusclePaintPanel {
            id: musclePanel
            visible: pane.tool.mode === "MUSCLE_PAINT"
            state: pane.tool.muscle || ({})
            onVisibleChanged: if (visible) Qt.callLater(() => pane.revealSection(musclePanel))
            onCurrentChanged: if (visible) Qt.callLater(() => pane.revealSection(musclePanel))
        }
        GuideLayersSurface {
            id: drawingLayer; objectName: "drawingGuideLayer"
            layers: pane.state.guides?.checkpoints || []; activeLayer: pane.state.guides?.active || ""
            emptySkeleton: App.selection.treeRows.length === 0
            preview: !!pane.state.showDrawingLayer; tissueStage: pane.tissueStage
            onChoose: layerId => App.runtime.run("guide.checkpoint.select", {checkpoint:layerId})
            onRebuild: layerId => App.runtime.run("guide.checkpoint.build", {checkpoint:layerId})
            onTogglePreview: App.runtime.run("workspace.update", {show_scp_guide:!preview})
        }
        CheckpointRepair { guides: pane.state.guides || ({}) }
        ColumnLayout {
            id: authoringActions
            visible: !musclePanel.visible && (pane.tissueStage || pane.tool.guide_active)
            Layout.fillWidth: true
            spacing: Theme.gap
            readonly property bool painting: pane.tool.mode === "GUIDE_PAINT"
            readonly property var preview: pane.tool.guide || ({})
            readonly property bool pending: pane.tool.guide_pending || false
            readonly property bool guideReady: !!drawingLayer.selected.assignable

            UiButton {
                id: muscleAction
                objectName: "musclePaintAction"
                visible: !pane.tool.guide_active
                text: pane.paintEntry.pending ? "Cancel opening Muscle Paint" : "Muscle Paint"
                Layout.fillWidth: true
                primary: !pane.paintEntry.pending
                enabled: pane.paintEntry.pending || !App.runtime.state.waiting
                hint: pane.paintEntry.pending ? "The guide will keep building." : ""
                onClicked: {
                    if (pane.paintEntry.pending) App.drawingTools.dismissPaintEntry()
                    else App.drawingTools.begin("MUSCLE_PAINT")
                }
            }
            Label {
                objectName: "muscleEntryFeedback"
                Layout.fillWidth: true
                visible: muscleAction.visible && !!text
                wrapMode: Text.Wrap
                textFormat: Text.PlainText
                color: pane.paintEntry.error ? Theme.accent : Theme.muted
                text: pane.paintEntry.pending ? "Preparing the drawing checkpoint…"
                    : authoringActions.guideReady ? "" : pane.paintEntry.error
                    || App.skinPanel.readiness.scp_guide.reason || "Builds the layer, then opens the brush."
            }
            RowLayout {
                Layout.fillWidth: true
                UiButton {
                    id: paintAction
                    objectName: "guidePaintAction"
                    visible: pane.tool.mode !== "GUIDE_INTERIOR"
                    Layout.fillWidth: true; primary: authoringActions.painting
                    text: !authoringActions.painting ? "Paint muscle boundary"
                        : (authoringActions.preview.ready || authoringActions.pending) ? "Create tissue" : "Pick interior"
                    enabled: !App.runtime.state.waiting && (authoringActions.painting
                        ? !!authoringActions.preview.ready || (!authoringActions.pending && !pane.tool.choosing_interior && pane.tool.boundary_ready)
                        : authoringActions.guideReady)
                    onClicked: {
                        if (!authoringActions.painting) App.drawingTools.begin("GUIDE_PAINT")
                        else if (authoringActions.preview.ready) App.drawingTools.finish()
                        else App.drawingTools.pickGuideInterior()
                    }
                }
                UiButton {
                    objectName: "cancelGuideTool"
                    text: "Cancel"; visible: pane.tool.guide_active
                    onClicked: App.drawingTools.cancel()
                }
            }
            Label {
                objectName: "guideToolFeedback"
                Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted
                visible: !!text
                text: pane.tool.guide_message || authoringActions.preview.error
                    || (pane.tool.mode === "GUIDE_INTERIOR" ? "Click inside the selected boundary."
                    : !authoringActions.painting ? ""
                    : pane.tool.choosing_interior ? "Click inside the painted boundary."
                    : authoringActions.pending ? "Preparing patch preview…"
                    : authoringActions.preview.ready ? "Preview ready."
                    : pane.tool.boundary_ready ? "Choose Pick interior." : "Paint a closed boundary on the highlighted layer.")
            }
            UiButton {
                id: surfaceAction
                objectName: "guideSurfaceAction"
                Layout.fillWidth: true
                text: "Create surface from selected geodesics"
                visible: !pane.tool.guide_active
                enabled: authoringActions.guideReady && !App.runtime.state.waiting
                onClicked: App.drawingTools.begin("GUIDE_INTERIOR")
            }
        }
        GuideLayerActions { visible: pane.tissueStage && !pane.tool.guide_active; state: pane.state; selectedLayer: drawingLayer.selected }

        StageEditor {
            id: guideSettings; title: "Guide settings"; stateKey: "guide/settings"; modesName: "guideMode"
            visible: !pane.tool.guide_active
            choices: [{name:"Mesh",icon:"mesh"},{name:"Solver",icon:"sliders"},{name:"Contributor",icon:"target"},
                      {name:"Batches",icon:"copy"},{name:"Combined Qhull passes",icon:"guide-layers"}]
            readonly property bool numerical: current === "Mesh" || current === "Solver"
            readonly property var solverKeys: ["bending_multiplier","material_length_ratio","stop_motion"]
            readonly property var labels: ({bending_multiplier:"Bending multiplier", material_length_ratio:"Edge rest length ratio", stop_motion:"Motion threshold"})
            Repeater {
                model: (pane.state.parameters || []).filter(p => guideSettings.numerical && (guideSettings.solverKeys.includes(p.key) === (guideSettings.current === "Solver")))
                NumericSetting {
                    required property var modelData
                    objectName: modelData.object_name
                    label: guideSettings.labels[modelData.key] || modelData.label
                    value: modelData.value
                    minimum: modelData.minimum
                    maximum: modelData.maximum ?? Infinity
                    step: modelData.step
                    decimals: modelData.decimals
                    hint: modelData.label + " · " + modelData.hint
                    live: false
                    onEdited: value => pane.configure(modelData.key, decimals ? value : Math.round(value))
                }
            }
            Label {
                visible: !!text && guideSettings.numerical; Layout.fillWidth: true; wrapMode: Text.Wrap
                text: pane.state.configuration_state || ""; color: Theme.muted; font.pixelSize: 11
            }
            BatchSettings {
                id: batches
                visible: guideSettings.current === "Batches"
                function reveal() {
                    if (visible) pane.revealSection(batches)
                }
                onVisibleChanged: if (visible) Qt.callLater(reveal)
                onTopicChanged: if (visible) Qt.callLater(reveal)
                dataRows: pane.state.guides?.batches || []
                removedBatches: pane.state.guides?.removed_batches || []
                source: pane.state.contributor || ({})
            }
            CombinedPassSettings {
                visible: guideSettings.current === "Combined Qhull passes"
                guides: pane.state.guides
            }
            ColumnLayout {
                visible: guideSettings.current === "Contributor"; Layout.fillWidth: true
                Label {
                    visible: contributor.visible
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    text: contributor.source.name || ""
                    color: Theme.text
                    font.weight: Font.DemiBold
                }
                DraftSkinContributorSettings {
                    id: contributor; guidePanel: true; inlineContent: true
                    source: pane.state.contributor || ({})
                    onEditBatch: key => {
                        batches.selectBatch(key)
                        guideSettings.choice = "Batches"
                    }
                    densityParameter: source.scp ? (pane.state.parameters || []).find(p => p.key === "patch_remesh_density") : null
                }
            }
            Label {
                visible: guideSettings.current === "Contributor" && !pane.state.contributor?.scp
                text: "Select an SCP to edit its guide settings."
                color: Theme.muted; Layout.fillWidth: true; wrapMode: Text.Wrap
            }
        }
    }
}
