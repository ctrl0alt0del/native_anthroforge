import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Above the viewport: the gizmo's modes when something can be transformed, and view toggles.
Rectangle {
    id: bar
    required property var viewport
    readonly property var modes: viewport.editorState.gizmo?.visible ? viewport.editorState.gizmo.modes : []
    implicitHeight: 38; color: Theme.chrome
    Rectangle { width: parent.width; height: 1; anchors.bottom: parent.bottom; color: Theme.divider }
    RowLayout {
        anchors.fill: parent; anchors.leftMargin: Theme.gap; anchors.rightMargin: Theme.gap; spacing: Theme.compactGap
        Repeater {
            model: [["Move", "move", "W"], ["Rotate", "rotate", "E"], ["Scale", "scale", "R"]]
            UiButton {
                required property var modelData
                visible: bar.modes.includes(modelData[0])
                icon.source: "icons/" + modelData[1] + ".svg"; display: AbstractButton.IconOnly; flatStyle: true
                checkable: true; checked: bar.viewport.toolMode === modelData[0]
                hint: modelData[0] + " (" + modelData[2] + ")"
                onClicked: bar.viewport.toolMode = modelData[0]
            }
        }
        Label {
            Layout.fillWidth: true; Layout.leftMargin: bar.modes.length ? Theme.gap : Theme.compactGap; elide: Text.ElideRight
            color: Theme.muted; font.pixelSize: 11
            text: bar.prompt()
        }
        UiButton { text: "X-ray"; flatStyle: true; checkable: true; checked: bar.viewport.xray; visible: bar.viewport.stage !== "Preparation"; hint: "See the graph through the bone"; onClicked: bar.viewport.xray = checked }
        UiButton { icon.source: "icons/frame.svg"; display: AbstractButton.IconOnly; flatStyle: true; hint: "Frame bone (F)"; onClicked: bar.viewport.frame() }
    }
    function prompt() {
        const state = viewport.editorState;
        if (!state.active) return "";
        if (viewport.stage === "Preparation") return state.preparation?.mirror ? "Drag the gizmo to move or tilt the mirror plane." : "";
        if (viewport.stage === "Graph") return "Click a branch or control. Drag a junction or handle to move its rest point.";
        return state.gizmo?.visible ? "Drag the gizmo to shape the bone. Shift for fine steps, Esc cancels." : "Click a control to shape the bone.";
    }
}
