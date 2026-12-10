import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Shape (specification §6): the selected control's values, the rotation mode and FK root, and
// the deformed surface's settings. The gizmo in the viewport moves, turns and scales the control.
ColumnLayout {
    id: pane
    readonly property var service: App.graphEditor
    readonly property var info: service.state.shape || ({})
    readonly property var control: info.selection || null
    readonly property bool idle: !service.state.busy
    required property string toolMode
    function showControl() { topics.index = 0 }
    spacing: Theme.inset

    RowLayout {
        Layout.fillWidth: true
        Label {
            text: pane.control ? pane.control.label + " " + (pane.control.index + 1) : "Shape control"
            Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text
            font.pixelSize: 16; font.weight: Font.DemiBold
        }
        ToolIcon {
            id: resets; text: "Reset shape controls"; glyph: "more"
            enabled: pane.idle && (!!pane.control || !!pane.info.edited)
            onClicked: resetMenu.popup()
            UiMenu {
                id: resetMenu
                UiMenuItem { text: "Reset control"; enabled: pane.idle && !!pane.control; onTriggered: pane.service.gesture.resetControl() }
                UiMenuItem { text: "Reset all controls"; enabled: pane.idle && !!pane.info.edited; onTriggered: pane.service.gesture.resetAll() }
            }
        }
    }
    ShortcutPages {
        id: topics; objectName: "shapeTopics"; Accessible.name: "Shape settings"
        topics: ["Control", "Rotation mode", "Surface"]
    }
    GraphEditorGroup {
        title: pane.toolMode === "Scale" ? "Cross-section" : pane.toolMode === "Rotate" ? "Rotation" : "Position offset"; visible: topics.index === 0 && !!pane.control
        ColumnLayout {
            visible: !!pane.control; Layout.fillWidth: true; spacing: Theme.gap
            Repeater {
                model: pane.toolMode !== "Move" ? [] : [["Offset X", 0], ["Offset Y", 1], ["Offset Z", 2]]
                GraphEditorValue {
                    required property var modelData
                    label: modelData[0]; unit: "mm"; decimals: 2; step: 0.05; enabled: pane.idle
                    value: pane.control ? pane.control.offset[modelData[1]] : 0
                    onEdited: v => pane.service.gesture.setValue(modelData[1], v)
                }
            }
            Repeater {
                model: pane.toolMode !== "Rotate" ? [] : [["Rotation X", 3], ["Rotation Y", 4], ["Rotation Z", 5]]
                GraphEditorValue {
                    required property var modelData
                    label: modelData[0]; unit: "°"; decimals: 1; step: 0.5; enabled: pane.idle
                    hint: "World rotation vector about the deformed control"
                    value: pane.control ? pane.control.rotation[modelData[1] - 3] : 0
                    onEdited: v => pane.service.gesture.setValue(modelData[1], v)
                }
            }
            Repeater {
                model: pane.toolMode !== "Scale" ? [] : [["Scale", 6, "Uniform cross-section scale"], ["Width", 7, "Scale along the section's major axis"], ["Thickness", 8, "Scale along the section's minor axis"]]
                GraphEditorValue {
                    required property var modelData
                    label: modelData[0]; unit: "×"; decimals: 3; step: 0.01; minimum: 0.05; maximum: 20; enabled: pane.idle
                    hint: modelData[2]
                    value: pane.control ? pane.control.scales[modelData[1] - 6] : 1
                    onEdited: v => pane.service.gesture.setValue(modelData[1], v)
                }
            }
        }
    }
    GraphEditorGroup {
        title: "Rotation behaviour"; visible: topics.index === 1
        GridLayout {
            columns: pane.width < 230 ? 1 : 2
            Layout.fillWidth: true; columnSpacing: Theme.gap; rowSpacing: Theme.compactGap
            Label { text: "Mode"; color: Theme.muted; font.pixelSize: 11; Layout.fillWidth: true }
            UiCombo {
                Layout.preferredWidth: 135; Layout.fillWidth: pane.width < 230; enabled: pane.idle
                model: ["Local", "FK"]
                currentIndex: pane.info.rotation === "fk" ? 1 : 0
                hint: "Local turns the control alone; FK carries the part of the graph downstream of it"
                onActivated: index => pane.service.request("rotationMode", {mode: index === 1 ? "fk" : "local"})
            }
        }
        ColumnLayout {
            visible: pane.info.rotation === "fk"; Layout.fillWidth: true; spacing: Theme.gap
            GraphEditorFact { label: "FK root"; value: (pane.info.rootChosen ? "Control " : "Centre, control ") + ((pane.info.root ?? 0) + 1) }
            Label {
                visible: !!pane.control?.inLoop; Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.danger; font.pixelSize: 11
                text: "This control lies inside a loop of the graph; FK rotation is unavailable here."
            }
            RowLayout {
                Layout.fillWidth: true; spacing: Theme.gap
                UiButton {
                    text: "Use as root"; Layout.fillWidth: true; enabled: pane.idle && !!pane.control && pane.control.index !== pane.info.root
                    onClicked: pane.service.request("fkRoot", {control: pane.control.index})
                }
                UiButton {
                    text: "Automatic"; enabled: pane.idle && !!pane.info.rootChosen
                    hint: "The control at the graph centre"
                    onClicked: pane.service.request("fkRoot", {control: -1})
                }
            }
        }
    }
    GraphEditorGroup {
        title: "Surface mesh"; visible: topics.index === 2
        GraphEditorValue {
            label: "Faces"; value: pane.info.faces || 1500; decimals: 0; step: 50; minimum: 100; maximum: 60000; enabled: pane.idle
            hint: "Face count of the deformed surface. Shape edits stay."
            onEdited: v => pane.service.request("surface", {faces: Math.round(v), smooth: pane.info.smooth})
        }
        GraphEditorValue {
            label: "Smoothing passes"; value: pane.info.smooth ?? 12; decimals: 0; step: 1; minimum: 0; maximum: 200; enabled: pane.idle
            hint: "Taubin smoothing of the rest surface before reduction. Shape edits stay."
            onEdited: v => pane.service.request("surface", {faces: pane.info.faces, smooth: Math.round(v)})
        }
    }
}
