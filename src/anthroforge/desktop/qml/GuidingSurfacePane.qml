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
    contentWidth: availableWidth
    function editContributor() {
        guideSettings.expanded = true
        guideMode.choice = "Contributor"
        contributor.expanded = true
        Qt.callLater(() => {
            contentItem.contentY = Math.max(0,Math.min(contributor.mapToItem(contentItem.contentItem,0,0).y,contentHeight-availableHeight))
        })
    }
    onToolChanged: {
        if (lastGuideMode && !tool.guide_active && visible) {
            const entry = lastGuideMode === "GUIDE_PAINT" ? paintAction : surfaceAction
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
        spacing: Theme.gap
        UiCheck { objectName: "previewGuideSurface"; text: "Preview guide surface"; checked: !!pane.state.showDrawingLayer; onClicked: App.runtime.run("workspace.update", {show_scp_guide:checked}) }
        Label { text: pane.tissueStage ? "Draw and snap on" : "Guide layer"; color: Theme.text }
        UiCombo {
            id: drawingLayer
            objectName: "drawingGuideLayer"
            Layout.fillWidth: true
            readonly property var layers: pane.state.guides?.layers || []
            model: layers.map(r => "Layer " + r.number + (r.number === 0 ? " · skeleton" : ""))
            currentIndex: layers.findIndex(r => r.id === pane.state.guides?.active)
            onActivated: index => App.runtime.run("guide.layer.select", {layer: layers[index].id})
        }
        Repeater {
            model: drawingLayer.layers
            RowLayout {
                required property var modelData
                Layout.fillWidth: true
                Label {
                    Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted
                    text: "Layer " + modelData.number + " · " + modelData.state
                        + (modelData.revision ? " · revision " + modelData.revision : "")
                        + (modelData.reason ? "\n" + modelData.reason : "")
                        + (modelData.warnings || []).map(w => "\nVolume overlap: " + w.names.join(", ")).join("")
                }
                UiButton { text: "Rebuild"; onClicked: App.runtime.run("guide.layer.build", {layer:modelData.id}) }
            }
        }
        ColumnLayout {
            id: authoringActions; visible: pane.tissueStage || pane.tool.guide_active
            Layout.fillWidth: true
            readonly property bool painting: pane.tool.mode === "GUIDE_PAINT"
            readonly property var preview: pane.tool.guide || ({})
            readonly property bool pending: pane.tool.guide_pending || false
            readonly property bool guideReady: !!drawingLayer.layers[drawingLayer.currentIndex]?.current

            RowLayout {
                Layout.fillWidth: true
                UiButton {
                    id: paintAction
                    objectName: "guidePaintAction"
                    visible: pane.tool.mode !== "GUIDE_INTERIOR"
                    Layout.fillWidth: true; primary: true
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
                    : !authoringActions.painting ? (authoringActions.guideReady ? "" : "Build or select a current drawing layer.")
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
        GuideLayerActions { visible: pane.tissueStage && !pane.tool.guide_active; state: pane.state; selectedLayer: drawingLayer.layers[drawingLayer.currentIndex] || ({}) }

        UiSection {
            id: guideSettings; title: "Guide settings"; stateKey: "guide/settings"; expanded: false
            visible: !pane.tool.guide_active
            Label { text: pane.state.configuration_state || ""; color: Theme.muted }
            EditorModes {
                id: guideMode; objectName: "guideMode"
                choices: [{name:"Mesh",icon:"mesh"},{name:"Solver",icon:"sliders"},{name:"Contributor",icon:"target"}]
                readonly property var solverKeys: ["bending_multiplier","material_length_ratio","stop_motion"]
            }
            Repeater {
                model: (pane.state.parameters || []).filter(p => guideMode.current !== "Contributor" && (guideMode.solverKeys.includes(p.key) === (guideMode.current === "Solver")))
                NumericSetting {
                    required property var modelData
                    objectName: modelData.object_name
                    label: modelData.label
                    value: modelData.value
                    minimum: modelData.minimum
                    maximum: modelData.maximum ?? Infinity
                    step: modelData.step
                    decimals: modelData.decimals
                    hint: modelData.hint
                    live: false
                    onEdited: value => pane.configure(modelData.key, decimals ? value : Math.round(value))
                }
            }
            ColumnLayout {
                visible: guideMode.current === "Contributor"; Layout.fillWidth: true
                Label { visible: contributor.visible; text: contributor.source.name || ""; color: Theme.text }
                DraftSkinContributorSettings {
                    id: contributor; guidePanel: true; inlineContent: true
                    source: pane.state.contributor || ({})
                    densityParameter: source.scp ? (pane.state.parameters || []).find(p => p.key === "patch_remesh_density") : null
                }
            }
            Label {
                visible: guideMode.current === "Contributor" && !pane.state.contributor?.scp
                text: "Select an SCP to edit its guide settings."
                color: Theme.muted; Layout.fillWidth: true; wrapMode: Text.Wrap
            }
        }
    }
}
