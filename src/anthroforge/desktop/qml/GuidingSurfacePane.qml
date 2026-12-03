import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiScrollView {
    id: pane
    readonly property var state: App.skinPanel.state
    contentWidth: availableWidth
    function configure(key, value) {
        const values = {};
        values[key] = value;
        App.runtime.run("guide.configure", {values: values});
    }
    ColumnLayout {
        width: pane.availableWidth
        spacing: Theme.gap
        Label { text: "Guiding Surface"; color: Theme.text; font.pixelSize: 16; font.bold: true }
        Label { text: "Draw and snap on"; color: Theme.text }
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
        GuideLayerActions { state: pane.state; selectedLayer: drawingLayer.layers[drawingLayer.currentIndex] || ({}) }
        Label { text: pane.state.configuration_state || ""; color: Theme.muted }
        Repeater {
            model: pane.state.parameters || []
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
        DraftSkinContributorSettings {
            guidePanel: true
            source: pane.state.contributor || ({})
            densityParameter: source.scp ? (pane.state.parameters || []).find(p => p.key === "patch_remesh_density") : null
        }
        Label {
            visible: !pane.state.contributor?.scp
            text: "Select an SCP to edit its guide settings."
            color: Theme.muted; Layout.fillWidth: true; wrapMode: Text.Wrap
        }
        UiButton {
            text: "Create surface from selected geodesics"
            enabled: !!drawingLayer.layers[drawingLayer.currentIndex]?.current && !App.drawingTools.state.active
            onClicked: {
                App.runtime.run("workspace.update", {show_scp_guide:true})
                App.drawingTools.begin("GUIDE_INTERIOR")
            }
        }
        RowLayout {
            visible: App.drawingTools.state.mode === "GUIDE_INTERIOR"
            Label { text:"Click inside the selected boundary."; color:Theme.text }
            UiButton { text:"Cancel"; onClicked:App.drawingTools.cancel() }
        }
        UiButton {
            text: "Paint muscle boundary"
            enabled: !!drawingLayer.layers[drawingLayer.currentIndex]?.current && !paintActions.visible
            onClicked: {
                App.runtime.run("workspace.update", {show_scp_guide:true})
                App.drawingTools.begin("GUIDE_PAINT")
            }
        }
        ColumnLayout {
            id: paintActions
            visible: App.drawingTools.state.mode === "GUIDE_PAINT"
            readonly property var preview: App.drawingTools.state.guide || ({})
            Label {
                Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted
                text: paintActions.preview.error || (App.drawingTools.state.choosing_interior ? "Click inside the boundary." :
                      (paintActions.preview.ready ? "Preview · " + paintActions.preview.faces + " triangles" : "Paint and join the boundary endpoints."))
            }
            RowLayout {
                UiButton { text:"Pick interior"; enabled:App.drawingTools.state.count>=3; onClicked:App.drawingTools.pickGuideInterior() }
                UiButton { text:"Create tissue"; enabled:!!paintActions.preview.ready; onClicked:App.drawingTools.finish() }
                UiButton { text:"Cancel"; onClicked:App.drawingTools.cancel() }
            }
        }
    }
}
