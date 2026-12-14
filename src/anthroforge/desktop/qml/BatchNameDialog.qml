import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiDialog {
    id: dialog
    required property string fieldName
    required property string acceptName
    required property string verb
    required property var submit
    parent: Overlay.overlay
    anchors.centerIn: parent
    modal: true
    focus: true
    width: Math.min(360, parent.width - 2 * Theme.inset)

    function begin(value) {
        issue.text = ""
        field.text = value
        open()
    }
    function commit() {
        if (submit(field.text.trim())) accept()
        else {
            issue.text = App.runtime.state.message
            field.forceActiveFocus()
        }
    }
    onOpened: {
        field.forceActiveFocus()
        field.selectAll()
    }
    contentItem: ColumnLayout {
        spacing: Theme.gap
        UiField {
            id: field
            objectName: dialog.fieldName
            Layout.fillWidth: true
            placeholderText: "Name"
            Accessible.name: dialog.title
            onAccepted: if (save.enabled) dialog.commit()
            onTextEdited: issue.text = ""
        }
        Label {
            id: issue
            visible: !!text
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            color: Theme.accent
        }
        RowLayout {
            Layout.alignment: Qt.AlignRight
            UiButton { text: "Cancel"; onClicked: dialog.reject() }
            UiButton {
                id: save
                objectName: dialog.acceptName
                text: dialog.verb
                primary: true
                enabled: !!field.text.trim() && !App.runtime.state.waiting
                onClicked: dialog.commit()
            }
        }
    }
}
