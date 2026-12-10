import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: pane
    readonly property var service: App.graphEditor
    readonly property var info: service.state.graph || ({})
    readonly property var selection: info.selection
    readonly property bool idle: !service.state.busy
    spacing: Theme.inset

    GraphEditorGroup {
        visible: !!pane.selection
        title: (pane.selection?.label || "") + " " + ((pane.selection?.index ?? 0) + 1)
        Label {
            visible: pane.selection?.kind === "control"
            Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted
            text: pane.selection?.movable ? "Drag this handle along its branch." : "Use Shape to move this control."
        }
        UiButton {
            visible: !!pane.selection && pane.selection.kind !== "control"
            enabled: pane.idle
            text: pane.selection?.kind === "pruned" ? "Restore branch" : pane.selection?.leaf ? "Delete branch" : "Merge junctions"
            hint: pane.selection?.kind === "pruned" ? "Restore this branch at every detail level"
                  : pane.selection?.leaf ? "Remove this end branch (Delete)" : "Join the two ends of this branch into one junction"
            onClicked: {
                const pick = pane.selection;
                if (pick.kind === "pruned") pane.service.request("restore", {pruned: pick.index});
                else pane.service.request(pick.leaf ? "delete" : "merge", {branch: pick.index});
            }
        }
    }
    ShortcutPages { id: topics; objectName: "graphTopics"; Accessible.name: "Graph settings"; topics: ["Detail", "Statistics"] }
    GraphEditorGroup {
        visible: topics.index === 0
        title: "Branch detail"
        GraphEditorValue {
            label: "Detail level"; value: pane.info.threshold ?? 3; decimals: 2; step: 0.05; minimum: 0; maximum: 100; enabled: pane.idle
            hint: "Prune end branches below this length-to-thickness ratio. Loops always stay."
            onEdited: v => pane.service.request("threshold", {value: v})
        }
        UiCheck {
            text: "Mirror-symmetric graph"; checked: !!pane.info.mirrored; enabled: pane.idle && !!pane.info.canMirror
            hint: pane.info.canMirror ? "Build and edit branches in mirror pairs" : "Fit a mirror plane in Preparation first"
            onToggled: pane.service.request("graphMirroring", {on: checked})
        }
        Label {
            visible: !pane.info.canMirror
            Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted
            text: "Fit a plane in Preparation to mirror branches."
        }
    }
    GraphEditorGroup {
        visible: topics.index === 1
        title: "Graph statistics"
        Repeater {
            model: [["Branches", "branches"], ["Junctions", "junctions"], ["Controls", "controls"], ["Pruned branches", "pruned"], ["Slid handles", "slides"]]
            GraphEditorFact {
                required property var modelData
                label: modelData[0]; value: String(pane.info[modelData[1]] ?? 0)
            }
        }
    }
}
