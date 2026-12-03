import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: actions
    required property var state
    required property var selectedLayer
    readonly property var move: state.move || ({})
    readonly property var layers: state.guides?.layers || []
    readonly property bool moving: !!move.phase && move.phase !== "idle"
    Layout.fillWidth: true
    UiCheck {
        text: "Show drawing layer"
        checked: !!actions.state.showDrawingLayer
        onClicked: App.runtime.run("workspace.update", {show_scp_guide:checked})
    }
    UiButton {
        text: "Delete empty layer…"
        visible: !!actions.selectedLayer?.removable && !actions.moving
        onClicked: removal.open()
    }
    Dialog {
        id: removal
        implicitWidth: 380
        implicitHeight: 240
        width: Math.min(420, actions.width)
        title: "Delete layer " + (actions.selectedLayer?.number ?? "")
        modal: true
        standardButtons: Dialog.Ok | Dialog.Cancel
        contentItem: Label {
            wrapMode: Text.Wrap
            text: "Rebind the following constructions and select the preceding layer?\n" +
                  ((actions.selectedLayer?.bindings || []).map(o => o.name).join(", ") || "No bound constructions.")
        }
        onAccepted: App.runtime.run("guide.layer.delete", {layer:actions.selectedLayer.id,
                                   rebind:true,active:actions.selectedLayer.predecessor})
    }
    RowLayout {
        visible: !!actions.state.tissueLayer && !actions.moving
        UiCombo {
            id: destination
            Layout.fillWidth: true
            model: actions.layers.map(r => "Layer " + r.number)
        }
        UiButton {
            text: "Move tissue"
            enabled: !!actions.layers[destination.currentIndex] &&
                     actions.layers[destination.currentIndex].id !== actions.state.tissueLayer
            onClicked: App.runtime.run("guide.move.begin", {target:actions.state.contributor.owner,
                                       layer:actions.layers[destination.currentIndex].id})
        }
    }
    Label {
        Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted
        visible: actions.moving
        text: actions.move.error || ({rebuilding:"Building the destination without this tissue.",
              awaiting_place:"The destination is ready for placement.",placing:"Evaluating placement.",
              review:"Review the tissue and its guide in the viewport."})[actions.move.phase] || actions.move.phase
    }
    GuideMoveLandmarks {
        id: landmarks
        move: actions.move
        visible: actions.moving && !!Object.keys(move.landmarks || {}).length
        onVisibleChanged: if (!visible) corrections = ({})
    }
    RowLayout {
        visible: actions.moving
        UiButton {
            text: "Place"
            enabled: ["awaiting_place","placement_failed","review"].includes(actions.move.phase)
            onClicked: App.runtime.run("guide.move.place", {corrections:landmarks.corrections})
        }
        UiButton {
            text: "Confirm placement"; enabled: actions.move.phase === "review"
            onClicked: App.runtime.run("guide.move.commit", {})
        }
        UiButton { text: "Cancel move"; onClicked: App.runtime.run("guide.move.cancel", {}) }
    }
}
