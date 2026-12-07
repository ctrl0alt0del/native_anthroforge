import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Graph refinement (specification §5.2–5.3): detail level, graph mirroring, and the selected
// branch or control with the actions it allows. Rest points move by dragging in the viewport.
ColumnLayout {
    id: pane
    readonly property var service: App.graphEditor
    readonly property var data: service.state.graph || ({})
    readonly property var selection: data.selection || null
    readonly property bool idle: !service.state.busy
    spacing: Theme.gap

    UiSection {
        title: "Detail"; stateKey: "graphEditor.detail"
        GraphEditorValue {
            label: "Detail level"; value: pane.data.threshold || 3; decimals: 2; step: 0.05; minimum: 0; maximum: 100; enabled: pane.idle
            hint: "End branches rank by length divided by base thickness; branches below this level are pruned. Loops are never pruned."
            onEdited: v => pane.service.request("threshold", {value: v})
        }
        Slider {
            id: detailSlider
            Layout.fillWidth: true; from: 0; to: 12; stepSize: 0.05; enabled: pane.idle
            value: pane.data.threshold || 3
            Accessible.name: "Detail level"
            onPressedChanged: if (!pressed && Math.abs(value - (pane.data.threshold || 3)) > 1e-9) pane.service.request("threshold", {value: value})
        }
        GraphEditorFact { label: "Branches"; value: String(pane.data.branches ?? "–") }
        GraphEditorFact { label: "Junctions"; value: String(pane.data.junctions ?? "–") }
        GraphEditorFact { label: "Controls"; value: String(pane.data.controls ?? "–") }
        GraphEditorFact { label: "Pruned branches"; value: String(pane.data.pruned ?? "–") }
        GraphEditorFact { label: "Moved rest points"; value: String(pane.data.moves ?? 0) }
    }
    UiSection {
        title: "Mirroring"; stateKey: "graphEditor.mirroring"
        UiCheck {
            text: "Mirror-symmetric graph"; checked: !!pane.data.mirrored; enabled: pane.idle && !!pane.data.canMirror
            hint: pane.data.canMirror ? "Build the graph in mirror pairs about the bone's plane; edits apply to both twins" : "Set a mirror plane in Preparation first"
            onToggled: pane.service.request("graphMirroring", {on: checked})
        }
    }
    UiSection {
        title: "Selection"; stateKey: "graphEditor.selection"
        Label {
            visible: !pane.selection; Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted; font.pixelSize: 11
            text: "Click a branch to delete or merge it, or a faded pruned branch to restore it. Drag a junction or handle to move its rest point."
        }
        ColumnLayout {
            visible: !!pane.selection; Layout.fillWidth: true; spacing: Theme.gap
            Label { text: pane.selection?.label || ""; color: Theme.text; font.weight: Font.DemiBold }
            Label {
                visible: pane.selection?.kind === "control"; Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted; font.pixelSize: 11
                text: pane.selection?.movable ? "Drag it in the viewport to move its rest point. The surface stays and is re-bound." : "Graph ends cannot move in the Graph stage; shape them in Shape."
            }
            UiButton {
                visible: pane.selection?.kind === "branch" && pane.selection.leaf; text: "Delete branch"; Layout.fillWidth: true; enabled: pane.idle
                hint: "Remove this end branch (Delete)"
                onClicked: pane.service.request("delete", {branch: pane.selection.index})
            }
            UiButton {
                visible: pane.selection?.kind === "branch" && !pane.selection.leaf; text: "Merge junctions"; Layout.fillWidth: true; enabled: pane.idle
                hint: "Merge the two junctions this branch joins into one"
                onClicked: pane.service.request("merge", {branch: pane.selection.index})
            }
            UiButton {
                visible: pane.selection?.kind === "pruned"; text: "Restore branch"; Layout.fillWidth: true; enabled: pane.idle
                hint: "Bring back this branch at every detail level"
                onClicked: pane.service.request("restore", {pruned: pane.selection.index})
            }
        }
    }
}
