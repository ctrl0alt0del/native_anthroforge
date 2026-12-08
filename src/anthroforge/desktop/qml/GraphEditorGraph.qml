import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// Graph refinement (specification §5.2–5.3): detail level, graph mirroring, and the selected
// branch or control with the actions it allows. Handles slide along their branch by dragging.
ColumnLayout {
    id: pane
    readonly property var service: App.graphEditor
    readonly property var info: service.state.graph || ({})
    readonly property var selection: info.selection || null
    readonly property bool idle: !service.state.busy
    spacing: Theme.gap

    UiSection {
        title: "Detail"; stateKey: "graphEditor.detail"
        GraphEditorValue {
            label: "Detail level"; value: pane.info.threshold || 3; decimals: 2; step: 0.05; minimum: 0; maximum: 100; enabled: pane.idle
            hint: "End branches rank by length divided by base thickness; branches below this level are pruned. Loops are never pruned."
            onEdited: v => pane.service.request("threshold", {value: v})
        }
        GraphEditorFact { label: "Branches"; value: String(pane.info.branches ?? "–") }
        GraphEditorFact { label: "Junctions"; value: String(pane.info.junctions ?? "–") }
        GraphEditorFact { label: "Controls"; value: String(pane.info.controls ?? "–") }
        GraphEditorFact { label: "Pruned branches"; value: String(pane.info.pruned ?? "–") }
        GraphEditorFact { label: "Slid handles"; value: String(pane.info.slides ?? 0) }
    }
    UiSection {
        title: "Mirroring"; stateKey: "graphEditor.mirroring"
        UiCheck {
            text: "Mirror-symmetric graph"; checked: !!pane.info.mirrored; enabled: pane.idle && !!pane.info.canMirror
            hint: pane.info.canMirror ? "Build the graph in mirror pairs about the bone's plane; edits apply to both twins" : "Set a mirror plane in Preparation first"
            onToggled: pane.service.request("graphMirroring", {on: checked})
        }
    }
    UiSection {
        title: "Selection"; stateKey: "graphEditor.selection"
        Label {
            visible: !pane.selection; Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted; font.pixelSize: 11
            text: "Click a branch to delete or merge it, or a faded pruned branch to restore it. Drag a handle to slide it along its branch."
        }
        ColumnLayout {
            visible: !!pane.selection; Layout.fillWidth: true; spacing: Theme.gap
            Label { text: pane.selection?.label || ""; color: Theme.text; font.weight: Font.DemiBold }
            Label {
                visible: pane.selection?.kind === "control"; Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted; font.pixelSize: 11
                text: pane.selection?.movable ? "Drag it in the viewport to slide it along its branch, up to its neighbours. The branch keeps its shape." : "Junctions and graph ends stay in the Graph stage; shape them in Shape."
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
