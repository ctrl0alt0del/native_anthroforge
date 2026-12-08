import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// The editor's stages in order; a stage opens once the earlier one produced its input.
RowLayout {
    id: selector
    property var stages: ({})
    property string stage: "Preparation"
    signal chosen(string name)
    spacing: 2
    Repeater {
        model: [["Preparation", "Prepare the mesh first"], ["Graph", "Extract the graph in Preparation first"], ["Shape", "Extract the graph in Preparation first"]]
        UiButton {
            required property var modelData
            objectName: "graphEditorStage" + modelData[0]
            text: modelData[0]; checked: selector.stage === modelData[0]
            flatStyle: true; horizontalPadding: Theme.inset; implicitWidth: implicitContentWidth + 2 * Theme.inset
            enabled: selector.enabled && !!selector.stages[modelData[0]]
            hint: !!selector.stages[modelData[0]] ? "" : modelData[1]
            Accessible.role: Accessible.PageTab
            background: Rectangle {
                radius: Theme.radius; color: parent.checked ? Theme.selection : parent.hovered ? Theme.hover : "transparent"
                border.color: parent.visualFocus ? Theme.focus : "transparent"
                Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 2; visible: parent.parent.checked; color: Theme.accent }
            }
            onClicked: selector.chosen(modelData[0])
        }
    }
}
