import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// One weight field per bound element of a hook, with unlink; the object's Hooks topic and the
// hook inspector share it.
ColumnLayout {
    id: list
    required property string hook
    required property var elements
    property bool showOwner: true
    Layout.fillWidth: true; spacing: 0
    Repeater {
        model: list.elements
        RowLayout {
            id: row
            required property var modelData
            readonly property var element: ({kind: modelData.kind, target: modelData.target, part: modelData.part})
            Layout.fillWidth: true; spacing: Theme.gap / 2
            NumericSetting {
                label: list.showOwner ? row.modelData.owner + " · " + row.modelData.label : row.modelData.label
                decimals: 2; minimum: 0; maximum: 1; step: 0.05; value: row.modelData.weight
                onEdited: value => App.authoring.edit("hook.weight", {control: list.hook, element: row.element, value: value})
            }
            ToolIcon {
                text: "Unlink " + row.modelData.label; glyph: "close"; implicitWidth: 30
                onClicked: App.authoring.edit("hook.unlink", {control: list.hook, elements: [row.element]})
            }
        }
    }
}
