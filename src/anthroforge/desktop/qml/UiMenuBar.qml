import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

MenuBar {
    id: bar
    property bool workbench: false
    property string primaryMenu: ""
    spacing: workbench ? 4 : 0
    background: Item {}
    delegate: MenuBarItem {
        id: control
        readonly property bool emphasized: bar.workbench && control.text === bar.primaryMenu
        readonly property bool active: down || highlighted
        objectName: "menuBar" + text
        implicitHeight: Theme.controlHeight
        leftPadding: Theme.inset; rightPadding: Theme.inset
        font.weight: emphasized ? Font.DemiBold : Font.Normal
        Keys.onDownPressed: event => {
            event.accepted = bar.workbench && !!control.menu && !control.menu.visible
            if (event.accepted) control.triggered()
        }
        contentItem: RowLayout {
            spacing: 6
            Image { visible: control.emphasized; source: "icons/plus.svg"; sourceSize: Qt.size(14, 14) }
            Text {
                text: control.text; font: control.font
                color: control.active || control.emphasized ? Theme.accent : Theme.text
                verticalAlignment: Text.AlignVCenter
            }
            Image {
                visible: bar.workbench; source: "icons/chevron-down.svg"
                sourceSize: Qt.size(10, 10); opacity: .8
            }
        }
        background: Rectangle {
            radius: Theme.radius
            color: control.active || control.emphasized ? Theme.selection : "transparent"
            border.color: control.visualFocus ? Theme.focus : control.emphasized ? Theme.selectionBorder : "transparent"
        }
    }
}
