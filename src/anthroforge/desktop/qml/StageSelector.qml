import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: stages
    required property bool canSwitch
    required property string activeStage
    signal chosen(string stage)
    spacing: 2
    Repeater {
        model: [{stage:"SCP", name:"Skeleton · SCP"}, {stage:"VCP", name:"Tissue · VCP"}, {stage:"Skin", name:"Final skin"}]
        UiButton {
            required property var modelData
            objectName: modelData.stage === "Skin" ? "openFinalSkin" : "stage" + modelData.stage
            text: modelData.name; checked: stages.activeStage === modelData.stage
            flatStyle: true; horizontalPadding: Theme.inset; implicitWidth: implicitContentWidth + 2 * Theme.inset
            enabled: checked || stages.canSwitch
            hint: enabled ? "" : "Finish the active tool to change stages"
            Accessible.role: Accessible.PageTab
            background: Rectangle {
                radius: Theme.radius; color: parent.checked ? Theme.selection : parent.hovered ? Theme.hover : "transparent"
                border.color: parent.visualFocus ? Theme.focus : "transparent"
                Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 2; visible: parent.parent.checked; color: Theme.accent }
            }
            onClicked: stages.chosen(modelData.stage)
        }
    }
}
