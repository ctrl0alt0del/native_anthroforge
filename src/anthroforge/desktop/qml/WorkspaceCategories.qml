import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: categories
    signal toggled(string field, string key, bool add)
    Layout.fillWidth: true; spacing: 2
    component CategoryToggle: ToolIcon {
        implicitWidth: 32; implicitHeight: 28; glyphSize: 16
        background: Rectangle {
            radius: Theme.radius; color: parent.hovered ? Theme.hover : "transparent"
            border.color: parent.visualFocus ? Theme.focus : "transparent"
        }
        opacity: checked ? 1 : 0.5
    }
    Repeater {
        model: ["geometry","curves","points","handles","hooks","cages","anchors"]
        Rectangle {
            id: line; required property string modelData; required property int index
            Layout.fillWidth: true; implicitHeight: 34; radius: Theme.radius
            color: index % 2 === 0 ? Theme.panel : "transparent"
            readonly property bool shown: !App.runtime.state.hidden_categories.includes(modelData)
            RowLayout {
                anchors.fill: parent; anchors.leftMargin: Theme.gap; anchors.rightMargin: 3; spacing: 2
                Label { text: line.modelData.charAt(0).toUpperCase() + line.modelData.slice(1); color: line.shown ? Theme.text : Theme.muted; Layout.fillWidth: true }
                CategoryToggle { objectName: "show_"+line.modelData; text: (line.shown ? "Hide " : "Show ")+line.modelData; glyph: line.shown ? "eye" : "eye-off"; checked: line.shown; onClicked: categories.toggled("hidden_categories",line.modelData,line.shown) }
                CategoryToggle { objectName: "select_"+line.modelData; text: (checked ? "Disable picking for " : "Enable picking for ")+line.modelData; glyph: "target"; opacity: line.modelData === "anchors" ? 0 : enabled && checked ? 1 : 0.4; enabled: line.modelData !== "anchors" && line.shown; checked: !App.runtime.state.unpickable_categories.includes(line.modelData); onClicked: categories.toggled("unpickable_categories",line.modelData,checked) }
            }
        }
    }
}
