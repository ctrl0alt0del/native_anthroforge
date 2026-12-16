import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs

UiDialog {
    id: dialog
    objectName: "meshFitImport"
    parent: Overlay.overlay
    anchors.centerIn: parent
    title: "Membrane from mesh"
    width: 372
    modal: true
    readonly property var state: App.meshFit.state
    property bool reading: false
    closePolicy: Popup.CloseOnEscape
    onAboutToHide: {
        if (!reading) return
        reading = false
        if (state.busy) App.meshFit.run("mesh_fit.cancel", {})
    }
    Connections {
        target: App.meshFit
        function onRequested() { picker.open() }
        function onChanged() {
            if (!dialog.reading || dialog.state.busy) return
            dialog.reading = false
            if (!dialog.state.importError) dialog.close()
        }
    }
    FileDialog {
        id: picker
        title: "Choose a closed mesh"
        nameFilters: ["Triangle meshes (*.obj *.stl *.ply)"]
        onAccepted: dialog.open()
    }
    contentItem: ColumnLayout {
        spacing: Theme.gap
        Label {
            Layout.fillWidth: true; color: Theme.text; elide: Text.ElideMiddle
            text: decodeURIComponent(picker.selectedFile.toString().split("/").pop())
        }
        Label {
            Layout.fillWidth: true; color: Theme.muted; wrapMode: Text.WordWrap
            text: "Fit a closed mesh to the selected checkpoint. Only approved Membranes are saved."
        }
        RowLayout {
            Label { text: "File units"; color: Theme.text }
            UiCombo { id: units; model: ["Millimetres", "Centimetres", "Metres"]; Layout.fillWidth: true }
        }
        UiCheck { id: up; text: "Y axis points up" }
        Label {
            Layout.fillWidth: true; visible: !!text; wrapMode: Text.WordWrap; color: Theme.accent
            text: dialog.state.busy ? dialog.state.label + "…" : dialog.state.importError || ""
        }
        RowLayout {
            UiButton {
                text: "Cancel"; Layout.fillWidth: true
                onClicked: dialog.reject()
            }
            UiButton {
                primary: true; text: "Import mesh"; enabled: !dialog.state.busy
                Layout.fillWidth: true; objectName: "meshFitImportConfirm"
                onClicked: {
                    App.meshFit.load(picker.selectedFile.toString(), [.001, .01, 1][units.currentIndex], up.checked)
                    dialog.reading = dialog.state.busy
                }
            }
        }
    }
}
