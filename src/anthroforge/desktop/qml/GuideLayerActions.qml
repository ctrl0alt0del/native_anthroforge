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
}
