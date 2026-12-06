import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: areas
    required property string page
    signal chosen(string page)
    spacing: 2; Layout.fillWidth: true
    Repeater {
        model: [{page:"Shape", name:"Objects", id:"openObjects"}, {page:"Guide", name:"Guide", id:"openGuideLayers"},
                {page:"Shortcuts", name:"Controls", id:"openModelControls"}]
        UiButton {
            required property var modelData
            objectName: modelData.id; text: modelData.name
            checked: areas.page === modelData.page; flatStyle: true
            Layout.fillWidth: true
            hint: ({Shape:"Browse anatomy and construction", Guide:"Guide surface and layers", Shortcuts:"Model controls and shortcuts"})[modelData.page]
            background: Rectangle {
                color: parent.hovered || parent.visualFocus ? Theme.hover : "transparent"
                radius: Theme.radius; border.color: parent.visualFocus ? Theme.focus : "transparent"
                Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 2; color: Theme.muted; visible: areas.page === modelData.page }
            }
            onClicked: if (areas.page !== modelData.page) areas.chosen(modelData.page)
        }
    }
}
