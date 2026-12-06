import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ToolIcon {
    id: bodyFromGuide
    required property var selected
    objectName: "bodyFromGuide"; glyph: "mesh"; text: "Create body…"; visible: selected.kind === "CURVE"; hint: "Build a primitive using this guide"
    onClicked: shapes.open()
    UiMenu {
        id: shapes; y: -height - Theme.gap
        Repeater {
            model: ["Box", "Cylinder", "Capsule"]
            UiMenuItem { required property string modelData; text: modelData; onTriggered: App.authoring.createBodyFromGuide(bodyFromGuide.selected.id,modelData.toUpperCase()) }
        }
    }
}
