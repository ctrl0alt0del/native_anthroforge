import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: rail
    required property var choices
    property bool showName: true
    property bool compact: false
    property string choice: ""
    readonly property string current: choices.some(c => c.name === choice) ? choice : choices[0]?.name || ""
    Layout.fillWidth: showName; spacing: compact ? 2 : Theme.compactGap
    Repeater {
        model: rail.choices
        ToolIcon {
            required property var modelData
            objectName: rail.objectName + modelData.name
            implicitWidth: rail.compact ? 26 : 32; implicitHeight: 32; text: modelData.name; glyph: modelData.icon
            hint: modelData.hint || ""
            checked: rail.current === modelData.name
            Accessible.role: Accessible.PageTab; Accessible.selected: checked
            onClicked: rail.choice = modelData.name
        }
    }
    Label {
        visible: rail.showName; Layout.fillWidth: true; Layout.minimumWidth: 0; text: rail.current
        horizontalAlignment: Text.AlignRight; color: Theme.muted; elide: Text.ElideRight
    }
}
