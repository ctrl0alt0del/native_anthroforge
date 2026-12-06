import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiButton {
    id: action
    required property var selected
    text: "Create body from this guide…"; visible: selected.kind === "CURVE"; Layout.fillWidth: true
    onClicked: shapes.popup()
    UiMenu {
        id: shapes
        Repeater {
            model: ["Box", "Cylinder", "Capsule"]
            UiMenuItem { required property string modelData; text: modelData; onTriggered: App.authoring.createBodyFromGuide(action.selected.id,modelData.toUpperCase()) }
        }
    }
}
