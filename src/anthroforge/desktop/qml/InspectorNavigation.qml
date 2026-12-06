import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: nav
    required property var inspector
    readonly property var selected: inspector.selected
    readonly property var pages: selected.is_tissue ? ["Shape", "Weights & regions", "Evaluation", "Source & settings"] :
        selected.kind === "HOOK" ? ["Bindings", "Transform"] : ["Geometry", "Transform", "Bindings"]
    Layout.fillWidth: true; implicitHeight: 40; color: Theme.chrome
    Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: Theme.border }
    RowLayout {
        anchors.left: parent.left; anchors.leftMargin: Theme.inset; height: parent.height; spacing: Theme.gap
        UiButton {
            id: overview; objectName: "showEssentials"; text: "Overview"; flatStyle: true
            font.weight: nav.inspector.detailed ? Font.Normal : Font.DemiBold
            onClicked: nav.inspector.detailed = false
        }
        UiButton {
            id: topics; objectName: "allProperties"; flatStyle: true; glyph: "chevron-down"
            text: nav.inspector.detailed ? nav.inspector.componentPage : "All properties"
            font.weight: nav.inspector.detailed ? Font.DemiBold : Font.Normal
            onClicked: menu.open()
            UiMenu {
                id: menu; y: topics.height
                Repeater {
                    model: nav.pages
                    UiMenuItem {
                        required property string modelData
                        text: modelData; checked: nav.inspector.detailed && nav.inspector.componentPage === modelData
                        onTriggered: { nav.inspector.componentPage = modelData; nav.inspector.detailed = true }
                    }
                }
            }
        }
    }
    Rectangle {
        readonly property var tab: nav.inspector.detailed ? topics : overview
        x: Theme.inset + tab.x; width: tab.width; anchors.bottom: parent.bottom
        height: 2; color: Theme.accent
    }
}
