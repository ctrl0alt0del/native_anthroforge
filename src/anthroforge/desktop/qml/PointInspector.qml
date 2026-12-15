import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property var item
    readonly property bool anchor: item.kind === "ANCHOR"
    Layout.fillWidth: true; spacing: Theme.gap
    UiSection {
        title: panel.anchor ? "Anchor" : "Point"
        VectorSetting { visible: !panel.anchor; label: "Local position"; length: true; values: panel.item.point_position || [0,0,0]; onEdited: values=>App.runtime.run("construction.point.update",{target:panel.item.id,position:values}) }
        UiDetail { label: "World position"; value: (panel.item.world_position || []).map(v=>v.toFixed(4)).join(", ")+" m" }
        UiDetail { visible: panel.anchor; label: "Binding"; value: "Retained surface location" }
    }
    UiButton {
        text: "Create Anchor"; visible: !panel.anchor && !!panel.item.guide
        onClicked: App.construction.createConstruction("anchor.create", {source:panel.item.id})
    }
    UiButton {
        text: "Rebind Anchor"; visible: panel.anchor
        onClicked: App.runtime.run("anchor.rebind", {target:panel.item.id})
    }
    UiSection {
        id: guidePlacement
        visible: !panel.anchor && !panel.item.guide
        readonly property var guides: App.skinPanel.state.guides || ({})
        readonly property var layers: (guides.checkpoints || []).filter(layer => layer.assignable)
        readonly property var labels: layers.map(layer => layer.label)
        title: "Place on guide"
        Label { text: "Project the Point onto a checkpoint to follow its surface."; color: Theme.muted; wrapMode: Text.WordWrap; Layout.fillWidth: true }
        UiCombo {
            id: guideLayer; objectName: "pointGuideLayer"; hint: "Guide checkpoint"
            visible: guidePlacement.layers.length > 1; Layout.fillWidth: true
            model: guidePlacement.labels
            currentIndex: guidePlacement.layers.findIndex(layer => layer.id === guidePlacement.guides.active)
        }
        UiButton {
            objectName: "placePointOnGuide"; text: "Place on guide"
            enabled: guideLayer.currentIndex >= 0
            ToolTip.visible: hovered && !enabled; ToolTip.text: "Select a current checkpoint first."
            onClicked: App.runtime.run("construction.point.guide", {target:panel.item.id, checkpoint:guidePlacement.layers[guideLayer.currentIndex].id})
        }
    }
}
