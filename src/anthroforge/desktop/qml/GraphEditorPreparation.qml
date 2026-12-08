import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Preparation (specification §4): the bone, its repair report and working resolution, the mirror
// plane with its live residual, mirror half, and graph extraction.
ColumnLayout {
    id: pane
    readonly property var service: App.graphEditor
    readonly property var info: service.state.preparation || ({})
    readonly property var mirror: info.mirror || null
    readonly property bool idle: !service.state.busy
    spacing: Theme.gap

    UiSection {
        title: "Bone"; stateKey: "graphEditor.bone"
        GraphEditorFact { label: "Source file"; value: pane.info.file || "" }
        RowLayout {
            Layout.fillWidth: true; spacing: Theme.gap; visible: (pane.info.pieces || 1) > 1
            Label { text: "Connected piece"; color: Theme.muted; font.pixelSize: 11; Layout.fillWidth: true }
            UiCombo {
                Layout.preferredWidth: 150; enabled: pane.idle
                model: Array.from({length: pane.info.pieces || 1}, (_, i) => i === 0 ? "Largest" : "Piece " + (i + 1))
                currentIndex: pane.info.identity?.piece || 0
                hint: "Pieces after repair, largest area first"
                onActivated: index => pane.service.request("identity", {kind: pane.info.identity.kind, name: pane.info.identity.name, piece: index})
            }
        }
        GraphEditorFact {
            label: "Check"
            value: pane.info.closed ? "Closed manifold" : "Not closed manifold"
            valueColor: pane.info.closed ? Theme.success : Theme.danger
        }
        Label {
            visible: pane.info.closed === false; Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted; font.pixelSize: 11
            text: "MCS needs one closed, consistently oriented piece. Repair could not fix what is listed below; the bone stays in Preparation."
        }
    }
    UiSection {
        title: "Repair report"; stateKey: "graphEditor.repair"; expanded: pane.info.closed === false
        Repeater {
            model: pane.info.report || []
            GraphEditorFact {
                required property var modelData
                label: modelData.label; value: String(modelData.value)
                valueColor: modelData.value > 0 && modelData.label.endsWith("left") ? Theme.danger : Theme.text
            }
        }
    }
    UiSection {
        title: "Working mesh"; stateKey: "graphEditor.working"
        GraphEditorValue {
            label: "Target faces"; value: pane.info.target || 9000; decimals: 0; step: 100; minimum: 500; maximum: 200000
            hint: "The quadric reduction keeps the working mesh closed and manifold. Changing it resets the graph."
            enabled: pane.idle
            onEdited: v => pane.service.request("target", {faces: Math.round(v)})
        }
        GraphEditorFact { label: "Faces"; value: pane.info.faces ? pane.info.faces.toLocaleString(Qt.locale(), "f", 0) : "–" }
        GraphEditorFact {
            label: "Volume change"
            value: pane.info.volumeChange === null || pane.info.volumeChange === undefined ? "–" : pane.info.volumeChange.toFixed(3) + " %"
        }
    }
    UiSection {
        title: "Mirror plane"; stateKey: "graphEditor.mirror"
        hint: "One plane per bone, shared by mirror half and graph mirroring. Drag the gizmo in the viewport to move or tilt it."
        RowLayout {
            Layout.fillWidth: true; spacing: Theme.gap
            UiButton {
                text: pane.mirror ? "Fit again" : "Fit plane"; Layout.fillWidth: true; enabled: pane.idle && pane.info.ready
                hint: "Fit the plane automatically: reflection plus rigid alignment"
                onClicked: pane.service.request("fitMirror", {})
            }
            UiButton {
                text: "Clear"; visible: !!pane.mirror; enabled: pane.idle
                onClicked: pane.service.request("clearMirror", {})
            }
        }
        ColumnLayout {
            visible: !!pane.mirror; Layout.fillWidth: true; spacing: Theme.gap
            GraphEditorFact { label: "Residual, overall"; value: pane.info.residual ? pane.info.residual.rms.toFixed(3) + " mm" : "–" }
            GraphEditorFact { label: "Residual, along normal"; value: pane.info.residual ? pane.info.residual.positive.toFixed(3) + " mm" : "–" }
            GraphEditorFact { label: "Residual, opposite"; value: pane.info.residual ? pane.info.residual.negative.toFixed(3) + " mm" : "–" }
            GraphEditorValue {
                label: "Shift along normal"; unit: "mm"; value: 0; decimals: 2; step: 0.05; enabled: pane.idle
                hint: "Move the plane along its normal; the residual updates when the shift is applied"
                onEdited: v => { if (v !== 0) pane.service.gesture.setPlane(v, pane.mirror.side); }
            }
            RowLayout {
                Layout.fillWidth: true; spacing: Theme.gap
                Label { text: "Source side"; color: Theme.muted; font.pixelSize: 11; Layout.fillWidth: true }
                UiCombo {
                    Layout.preferredWidth: 150; enabled: pane.idle
                    model: ["Along normal", "Opposite"]
                    currentIndex: pane.mirror && pane.mirror.side < 0 ? 1 : 0
                    hint: "The authoritative side for mirror half and graph mirroring"
                    onActivated: index => pane.service.gesture.setPlane(0, index === 0 ? 1 : -1)
                }
            }
            UiCheck { text: "Show reflection"; checked: pane.info.reflection; onToggled: pane.service.setReflection(checked) }
            UiCheck {
                text: "Mirror half"; checked: !!pane.info.mirrorHalf; enabled: pane.idle
                hint: "Build the working mesh from the source side and its reflection. The source mesh is unchanged."
                onToggled: pane.service.request("mirrorHalf", {on: checked})
            }
        }
    }
    UiSection {
        title: "Graph"; stateKey: "graphEditor.extract"
        Label {
            Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted; font.pixelSize: 11
            text: pane.info.ready ? "Mean Curvature Skeletons run on the working mesh. Running again replaces the graph." : "Extraction needs a working mesh that passed the check."
        }
        UiButton {
            text: pane.service.state.stages?.Graph ? "Extract again" : "Extract graph"; primary: true; Layout.fillWidth: true
            enabled: pane.idle && pane.info.ready
            onClicked: pane.service.request("extract", {})
        }
    }
}
