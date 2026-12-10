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
    spacing: Theme.inset

    GraphEditorGroup {
        title: pane.info.file || "Source mesh"
        GridLayout {
            columns: pane.width < 230 ? 1 : 2
            Layout.fillWidth: true; columnSpacing: Theme.gap; rowSpacing: Theme.compactGap; visible: (pane.info.pieces || 1) > 1
            Label { text: "Connected piece"; color: Theme.muted; font.pixelSize: 11; Layout.fillWidth: true }
            UiCombo {
                Layout.preferredWidth: 118; Layout.fillWidth: pane.width < 230; enabled: pane.idle
                model: Array.from({length: pane.info.pieces || 1}, (_, i) => i === 0 ? "Largest" : "Piece " + (i + 1))
                currentIndex: pane.info.identity?.piece || 0
                hint: "Pieces after repair, largest area first"
                onActivated: index => pane.service.request("identity", {kind: pane.info.identity.kind, name: pane.info.identity.name, piece: index})
            }
        }
        GraphEditorFact {
            label: "Mesh check"
            value: pane.info.closed ? "Closed manifold" : "Not closed manifold"
            valueColor: pane.info.closed ? Theme.success : Theme.danger
        }
        Label {
            visible: pane.info.closed === false; Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted; font.pixelSize: 11
            text: "Choose a closed piece or open Repair to inspect the mesh."
        }
    }
    ShortcutPages {
        id: topics; objectName: "preparationTopics"; Accessible.name: "Preparation settings"
        topics: ["Mesh", "Mirror", "Repair"]
        Component.onCompleted: index = pane.info.closed === false ? 2 : 0
    }
    GraphEditorGroup {
        title: "Working mesh"; visible: topics.index === 0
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
    GraphEditorGroup {
        title: "Mirror plane"; visible: topics.index === 1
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
            GraphEditorValue {
                label: "Shift along normal"; unit: "mm"; value: 0; decimals: 2; step: 0.05; enabled: pane.idle
                hint: "Move the plane along its normal; the residual updates when the shift is applied"
                onEdited: v => { if (v !== 0) pane.service.gesture.setPlane(v, pane.mirror.side); }
            }
            GridLayout {
            columns: pane.width < 230 ? 1 : 2
                Layout.fillWidth: true; columnSpacing: Theme.gap; rowSpacing: Theme.compactGap
                Label { text: "Source side"; color: Theme.muted; font.pixelSize: 11; Layout.fillWidth: true }
                UiCombo {
                    Layout.preferredWidth: 130; Layout.fillWidth: pane.width < 230; enabled: pane.idle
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
    GraphEditorGroup {
        title: "Fit residuals"; visible: topics.index === 1 && !!pane.mirror
        GraphEditorFact { label: "Residual, overall"; value: pane.info.residual ? pane.info.residual.rms.toFixed(3) + " mm" : "–" }
        GraphEditorFact { label: "Residual, along normal"; value: pane.info.residual ? pane.info.residual.positive.toFixed(3) + " mm" : "–" }
        GraphEditorFact { label: "Residual, opposite"; value: pane.info.residual ? pane.info.residual.negative.toFixed(3) + " mm" : "–" }
    }
    GraphEditorGroup {
        title: "Repair report"; visible: topics.index === 2
        Repeater {
            model: pane.info.report || []
            GraphEditorFact {
                required property var modelData
                label: modelData.label; value: String(modelData.value)
                valueColor: modelData.value > 0 && modelData.label.endsWith("left") ? Theme.danger : Theme.text
            }
        }
    }
}
