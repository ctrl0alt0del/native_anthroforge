import QtQuick
import QtQuick.Controls

TabButton {
    id: control
    property string hint: ""
    property bool vertical: false
    implicitHeight: Theme.controlHeight + 4
    padding: Theme.gap
    font.pixelSize: 12
    font.weight: checked ? Font.DemiBold : Font.Normal
    hoverEnabled: true
    Accessible.name: text
    Accessible.description: hint
    ToolTip.visible: hovered && !!hint
    ToolTip.text: hint
    ToolTip.delay: 500
    contentItem: Item {
        Text {
            anchors.centerIn: parent
            width: control.vertical ? parent.height : parent.width
            height: control.vertical ? parent.width : parent.height
            rotation: control.vertical ? -90 : 0
            text: control.text; font: control.font
            color: control.enabled && control.checked ? Theme.accent : control.enabled && control.hovered ? Theme.text : Theme.muted
            horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
    }
    background: Rectangle {
        radius: Theme.radius
        color: control.checked ? Theme.selection : control.hovered ? Theme.hover : "transparent"
        border.color: control.visualFocus ? Theme.focus : control.checked ? Theme.selectionBorder : "transparent"
    }
}
