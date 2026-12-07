import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Shape (specification §6): the selected control's values, the rotation mode and FK root, and
// the deformed surface's settings. The gizmo in the viewport moves, turns and scales the control.
ColumnLayout {
    id: pane
    readonly property var service: App.graphEditor
    readonly property var data: service.state.shape || ({})
    readonly property var control: data.selection || null
    readonly property bool idle: !service.state.busy
    spacing: Theme.gap

    UiSection {
        title: "Control"; stateKey: "graphEditor.control"
        Label {
            visible: !pane.control; Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted; font.pixelSize: 11
            text: "Click a control in the viewport to shape the bone there. W, E and R switch the gizmo between move, rotate and scale."
        }
        ColumnLayout {
            visible: !!pane.control; Layout.fillWidth: true; spacing: Theme.gap
            Label { text: (pane.control?.label || "") + " " + ((pane.control?.index ?? 0) + 1); color: Theme.text; font.weight: Font.DemiBold }
            Repeater {
                model: [["Offset X", 0], ["Offset Y", 1], ["Offset Z", 2]]
                GraphEditorValue {
                    required property var modelData
                    label: modelData[0]; unit: "mm"; decimals: 2; step: 0.05; enabled: pane.idle
                    value: pane.control ? pane.control.offset[modelData[1]] : 0
                    onEdited: v => pane.service.gesture.setValue(modelData[1], v)
                }
            }
            Repeater {
                model: [["Rotation X", 3], ["Rotation Y", 4], ["Rotation Z", 5]]
                GraphEditorValue {
                    required property var modelData
                    label: modelData[0]; unit: "°"; decimals: 1; step: 0.5; enabled: pane.idle
                    hint: "World rotation vector about the deformed control"
                    value: pane.control ? pane.control.rotation[modelData[1] - 3] : 0
                    onEdited: v => pane.service.gesture.setValue(modelData[1], v)
                }
            }
            Repeater {
                model: [["Scale", 6, "Uniform cross-section scale"], ["Width", 7, "Scale along the section's major axis"], ["Thickness", 8, "Scale along the section's minor axis"]]
                GraphEditorValue {
                    required property var modelData
                    label: modelData[0]; unit: "×"; decimals: 3; step: 0.01; minimum: 0.05; maximum: 20; enabled: pane.idle
                    hint: modelData[2]
                    value: pane.control ? pane.control.scales[modelData[1] - 6] : 1
                    onEdited: v => pane.service.gesture.setValue(modelData[1], v)
                }
            }
            UiButton { text: "Reset control"; Layout.fillWidth: true; enabled: pane.idle; onClicked: pane.service.gesture.resetControl() }
        }
        UiButton { text: "Reset all controls"; Layout.fillWidth: true; enabled: pane.idle && !!pane.data.edited; onClicked: pane.service.gesture.resetAll() }
    }
    UiSection {
        title: "Rotation"; stateKey: "graphEditor.rotation"
        RowLayout {
            Layout.fillWidth: true; spacing: Theme.gap
            Label { text: "Mode"; color: Theme.muted; font.pixelSize: 11; Layout.fillWidth: true }
            UiCombo {
                Layout.preferredWidth: 150; enabled: pane.idle
                model: ["Local", "FK"]
                currentIndex: pane.data.rotation === "fk" ? 1 : 0
                hint: "Local turns the control alone; FK carries the part of the graph downstream of it"
                onActivated: index => pane.service.request("rotationMode", {mode: index === 1 ? "fk" : "local"})
            }
        }
        ColumnLayout {
            visible: pane.data.rotation === "fk"; Layout.fillWidth: true; spacing: Theme.gap
            GraphEditorFact { label: "FK root"; value: (pane.data.rootChosen ? "Control " : "Centre, control ") + ((pane.data.root ?? 0) + 1) }
            Label {
                visible: !!pane.control?.inLoop; Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.danger; font.pixelSize: 11
                text: "This control lies inside a loop of the graph; FK rotation is unavailable here."
            }
            RowLayout {
                Layout.fillWidth: true; spacing: Theme.gap
                UiButton {
                    text: "Use as root"; Layout.fillWidth: true; enabled: pane.idle && !!pane.control && pane.control.index !== pane.data.root
                    onClicked: pane.service.request("fkRoot", {control: pane.control.index})
                }
                UiButton {
                    text: "Automatic"; enabled: pane.idle && !!pane.data.rootChosen
                    hint: "The control at the graph centre"
                    onClicked: pane.service.request("fkRoot", {control: -1})
                }
            }
        }
    }
    UiSection {
        title: "Surface"; stateKey: "graphEditor.surface"
        GraphEditorValue {
            label: "Faces"; value: pane.data.faces || 1500; decimals: 0; step: 50; minimum: 100; maximum: 60000; enabled: pane.idle
            hint: "Face count of the deformed surface. Shape edits stay."
            onEdited: v => pane.service.request("surface", {faces: Math.round(v), smooth: pane.data.smooth})
        }
        GraphEditorValue {
            label: "Smoothing passes"; value: pane.data.smooth ?? 12; decimals: 0; step: 1; minimum: 0; maximum: 200; enabled: pane.idle
            hint: "Taubin smoothing of the rest surface before reduction. Shape edits stay."
            onEdited: v => pane.service.request("surface", {faces: pane.data.faces, smooth: Math.round(v)})
        }
    }
}
