import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Beneath the viewport: the gizmo's modes when something can be transformed, and view toggles.
Rectangle {
    id: bar
    required property var viewport
    readonly property var modes: viewport.editorState.gizmo?.visible ? viewport.editorState.gizmo.modes : []
    implicitHeight: 38; color: Theme.chrome
    Rectangle { width: parent.width; height: 1; anchors.top: parent.top; color: Theme.divider }
    RowLayout {
        anchors.fill: parent; anchors.leftMargin: Theme.gap; anchors.rightMargin: Theme.gap; spacing: Theme.compactGap
        Repeater {
            model: [["Move", "move", "W"], ["Rotate", "rotate", "E"], ["Scale", "scale", "R"]]
            ToolIcon {
                required property var modelData
                visible: bar.modes.includes(modelData[0])
                glyph: modelData[1]; text: modelData[0]
                checkable: true; checked: (bar.modes.includes(bar.viewport.toolMode) ? bar.viewport.toolMode : "Move") === modelData[0]
                hint: modelData[2]
                onClicked: bar.viewport.chooseTool(modelData[0])
            }
        }
        Label {
            Layout.fillWidth: true; Layout.leftMargin: bar.modes.length ? Theme.gap : Theme.compactGap; elide: Text.ElideRight
            color: Theme.muted; font.pixelSize: 11
            text: bar.prompt()
        }
        UiButton { text: "X-ray"; flatStyle: true; checkable: true; checked: bar.viewport.xray; visible: bar.viewport.stage === "Graph"; hint: "See the graph through the bone"; onClicked: bar.viewport.xray = checked }
        UiButton { glyph: "frame"; text: "Frame bone"; display: AbstractButton.IconOnly; flatStyle: true; hint: "Frame bone (F)"; onClicked: bar.viewport.frame() }
    }
    function prompt() {
        const state = viewport.editorState;
        if (!state.active) return "";
        if (viewport.stage === "Preparation") return state.preparation?.mirror ? "Drag the gizmo to move or tilt the mirror plane." : "";
        if (viewport.stage === "Graph") return state.graph?.selection ? "" : "Select a branch or control.";
        return state.gizmo?.visible ? "Drag the gizmo to shape the bone. Shift for fine steps, Esc cancels." : "Click a control to shape the bone.";
    }
}
