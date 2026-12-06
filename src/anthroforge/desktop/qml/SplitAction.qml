import QtQuick
import QtQuick.Controls

UiButton {
    id: button
    required property var knife
    objectName: "startSplitTool"; text: "Split"; primary: knife.canStart
    hint: knife.blocker || "Cut the body at any interior position on its guide"
    onClicked: knife.canStart ? knife.startFromSelection() : explanation.open()
    Popup {
        id: explanation; width: 280; padding: Theme.inset; y: -height - Theme.gap
        onOpened: forceActiveFocus()
        background: Rectangle { color: Theme.panel; border.color: Theme.border; radius: Theme.radius }
        contentItem: Label { text: button.hint; color: Theme.text; wrapMode: Text.WordWrap }
    }
}
