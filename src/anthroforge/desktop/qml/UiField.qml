import QtQuick
import QtQuick.Controls

TextField {
    id: control
    implicitHeight: Theme.controlHeight
    leftPadding: 9; rightPadding: 9
    font.pixelSize: 12
    color: enabled ? Theme.text : Theme.muted
    placeholderTextColor: Theme.muted
    selectionColor: Theme.selection
    selectedTextColor: Theme.text
    selectByMouse: true
    background: Rectangle {
        radius: Theme.radius; color: Theme.field
        border.color: control.activeFocus ? Theme.focus : control.hovered && control.enabled ? Theme.muted : Theme.border
    }
}
