import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: nav
    required property bool tissueStage
    required property var inspector
    readonly property var selected: inspector.selected
    readonly property var pages: topics()
    function topics() {
        if (selected.is_tissue) return ["Shape", "Weights & regions", "Evaluation", "Source & settings"]
        if (selected.is_control) return selected.kind === "LATTICE" ? ["Cage resolution", "Cage weights", "Deformers", "Transform", "Bindings"] : ["Bindings", "Transform"]
        const primitive = inspector.body
        let result = primitive.subjects.slice()
        if (selected.is_construction) {
            if (!primitive.item.standalone && inspector.constructionTopic) result.push(inspector.constructionTopic)
            if (tissueStage && (App.selection.tissueAction.available || ["CURVE","SURFACE","POINT"].includes(selected.kind))) result.push("Create tissue")
        } else {
            if (inspector.hasDraftSettings) result.push("Guide surface")
            result.push("Display & evaluation")
        }
        return result.concat(["Transform", "Bindings"])
    }
    Layout.fillWidth: true; implicitHeight: 43; color: Theme.chrome
    Rectangle { width: parent.width; height: 1; color: Theme.border }
    RowLayout {
        anchors.fill: parent; anchors.leftMargin: Theme.inset; anchors.rightMargin: Theme.inset; spacing: Theme.gap
        Label { visible: !nav.inspector.detailed; text: "Properties"; color: Theme.muted; font.weight: Font.DemiBold }
        UiButton {
            id: topicsButton; objectName: "allProperties"; Layout.fillWidth: true
            text: nav.inspector.detailed ? nav.inspector.componentPage : "Choose a topic"; glyph: "chevron-down"
            Accessible.name: "Property topic · " + text
            onClicked: menu.open()
            UiMenu {
                id: menu; y: topicsButton.height; margins: Theme.gap
                Repeater {
                    model: nav.pages
                    UiMenuItem {
                        required property string modelData
                        text: modelData; checked: nav.inspector.detailed && nav.inspector.componentPage === text
                        onTriggered: { nav.inspector.componentPage = modelData; nav.inspector.detailed = true }
                    }
                }
            }
        }
        ToolIcon {
            objectName: "inspectTopologyLock"; text: "Topology locked · Show blockers"; glyph: "lock"
            visible: nav.inspector.detailed && nav.inspector.body.visible && nav.inspector.body.topologyLocked
            implicitWidth: 30; onClicked: nav.inspector.inspectRequested()
        }
        ToolIcon {
            visible: nav.inspector.detailed; objectName: "showEssentials"; text: "Close property editor"; glyph: "close"
            onClicked: nav.inspector.detailed = false
        }
    }
}
