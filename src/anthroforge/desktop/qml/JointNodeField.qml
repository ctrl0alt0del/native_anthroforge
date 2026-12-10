import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// One side of a graph joint: the control it uses and an eyedropper that picks another in the
// viewport, with both bones' graphs shown while it is active (specification_052 §5, Q20).
ColumnLayout {
    id: field
    required property string label
    required property string side      // "parent" or "child": the joint.pick argument.
    required property string owner     // The SCP whose control is picked.
    required property string child     // The jointed SCP.
    required property string parentId
    property string value: ""
    readonly property bool picking: App.graphPicker.active && App.graphPicker.field === side
    Layout.fillWidth: true
    spacing: 4
    Label { text: field.label; color: Theme.muted; font.pixelSize: 11 }
    RowLayout {
        Layout.fillWidth: true
        UiField {
            objectName: "jointNode_" + field.side; Layout.fillWidth: true; readOnly: true
            text: field.picking ? "Pick a node in the viewport…" : field.value
            Accessible.name: field.label
        }
        ToolIcon {
            objectName: "jointPick_" + field.side; glyph: "eyedropper"; checked: field.picking
            implicitWidth: 30; implicitHeight: Theme.controlHeight; glyphSize: 16
            text: field.picking ? "Cancel picking (Esc)" : "Pick the " + field.side + " node in the viewport"
            onClicked: field.picking ? App.graphPicker.cancel()
                : App.graphPicker.start(field.owner, "joint.pick", {entity: field.child}, field.side, [field.parentId, field.child])
        }
    }
}
