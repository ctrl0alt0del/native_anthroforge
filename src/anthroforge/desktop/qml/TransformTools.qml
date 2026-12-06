import QtQuick
import QtQuick.Layouts

RowLayout {
    id: tools
    required property var viewport
    signal chosen(string mode)
    spacing: 2
    UiButton {
        text: "Select"; glyph: "cursor"; flatStyle: true; objectName: "toolSelect"
        checked: tools.viewport.toolMode === "Select"; onClicked: tools.chosen("Select")
    }
    Repeater {
        model: [{name:"Move", icon:"move", command:"grab"}, {name:"Rotate", icon:"rotate", command:"turn"}, {name:"Scale", icon:"scale", command:"resize"}]
        UiButton {
            required property var modelData
            objectName: "tool" + modelData.name
            text: modelData.name; glyph: modelData.icon; flatStyle: true
            checked: tools.viewport.toolMode === modelData.name
            hint: modelData.name + " gizmo · " + tools.viewport.keyboard.shortcut(modelData.command) + " for mouse transform"
            onClicked: tools.chosen(modelData.name)
        }
    }
}
