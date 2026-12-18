import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiScrollView {
    id: pane
    required property bool tissueStage
    readonly property bool canImportMesh: paintAction.enabled && !pane.tool.guide_active && !App.meshFit.state.busy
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
            paintAction.forceActiveFocus()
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
        PreferenceChoice {
            visible: !pane.tissueStage
            controlName: "guideReconciliation"
            label: "Guide reconciliation"
            choices: ["Fast update", "Full rebuild"]
            selected: pane.state.guides?.reconciliation === "FULL" ? 1 : 0
            hint: "Fast update preserves guide topology. Full rebuild waits for you to choose Rebuild."
            onChosen: index => App.runtime.run("guide.reconciliation.set", {mode: index ? "FULL" : "FAST"})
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
        UiButton {
            id: paintAction
            objectName: "guidePaintAction"
            visible: pane.tissueStage && !pane.tool.guide_active
            Layout.fillWidth: true
            text: "Draw Membrane"
            enabled: !App.runtime.state.waiting && !!drawingLayer.selected.assignable
            onClicked: App.drawingTools.begin("GUIDE_PAINT")
        }
        UiButton {
            objectName: "meshFitEntry"; Layout.fillWidth: true
            text: "Membrane from mesh…"; glyph: "import"
            visible: paintAction.visible
            enabled: pane.canImportMesh
            onClicked: App.meshFit.request()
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
