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
    readonly property string currentTopic: !inspector.selectedKey ? ""
        : pages.includes(inspector.requestedTopic) ? inspector.requestedTopic : defaultTopic()
    function defaultTopic() {
        if (selected.is_tissue) return "Shape"
        if (selected.is_control) return selected.kind === "LATTICE" ? "Cage resolution" : "Bindings"
        if (selected.is_construction) {
            if (pages.includes("Fiber supports")) return "Fiber supports"
            if (pages.includes("Curve settings")) return "Curve settings"
            if (pages.includes(inspector.constructionTopic)) return inspector.constructionTopic
        }
        if (pages.includes("Body fit")) return "Body fit"
        if (pages.includes("Segment chain")) return "Segment chain"
        if (pages.includes("Sampling")) return "Sampling"
        return "Transform"
    }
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
    function category(topic) {
        if (["Transform","Bindings","Fiber supports","Source & settings"].includes(topic)) return "Placement & links"
        if (["Calculation","Guide surface","Display & evaluation","Evaluation","Create tissue"].includes(topic)) return "Surface & evaluation"
        return "Shape"
    }
    function groupedTopics() {
        const entries = []
        for (const group of ["Shape","Placement & links","Surface & evaluation"]) {
            const items = pages.filter(topic => category(topic) === group)
            items.forEach((name, i) => entries.push({name:name, heading:i === 0 ? group : ""}))
        }
        return entries
    }
    Layout.fillWidth: true; implicitHeight: 43; color: Theme.chrome
    Rectangle { width: parent.width; height: 1; color: Theme.border }
    RowLayout {
        anchors.fill: parent; anchors.leftMargin: Theme.inset; anchors.rightMargin: Theme.inset; spacing: Theme.gap
        Label { visible: !nav.inspector.detailed; text: "Properties"; color: Theme.muted; font.weight: Font.DemiBold }
        UiButton {
            id: topicsButton; objectName: "allProperties"; Layout.fillWidth: true
            text: nav.currentTopic; glyph: "chevron-down"
            Accessible.name: "Property topic · " + text
            onClicked: menu.open()
            UiMenu {
                id: menu; y: topicsButton.height; margins: Theme.gap
                Repeater {
                    model: nav.groupedTopics()
                    UiMenuItem {
                        id: topic
                        required property var modelData
                        text: modelData.name; checked: nav.currentTopic === text
                        topPadding: modelData.heading ? 28 : 5
                        implicitHeight: modelData.heading ? 54 : 29
                        Rectangle {
                            visible: !!topic.modelData.heading; width: parent.width; height: 21; y: 0
                            radius: 3; color: Theme.header
                            Label { anchors.left: parent.left; anchors.leftMargin: 8; anchors.verticalCenter: parent.verticalCenter
                                text: topic.modelData.heading; color: Theme.muted; font.pixelSize: 11; font.weight: Font.DemiBold }
                        }
                        onTriggered: { nav.inspector.requestedTopic = text; nav.inspector.collapsed = false }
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
            onClicked: nav.inspector.collapsed = true
        }
    }
}
