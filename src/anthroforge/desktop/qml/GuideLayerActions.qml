import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: actions
    required property var state
    required property var selectedLayer
    readonly property var move: state.move || ({})
    readonly property var layers: (state.guides?.checkpoints || []).filter(
        r => r.assignable && !(state.unavailableMoves || []).includes(r.id))
    readonly property bool moving: !!move.phase && move.phase !== "idle"
    Layout.fillWidth: true
    RowLayout {
        visible: actions.layers.some(r => r.id === actions.state.tissueLayer) && !actions.moving
        UiCombo {
            id: destination
            Layout.fillWidth: true
            model: actions.layers.map(r => r.label)
        }
        UiButton {
            text: "Move tissue"
            enabled: !!actions.layers[destination.currentIndex] &&
                     actions.layers[destination.currentIndex].id !== actions.state.tissueLayer
            onClicked: App.runtime.run("guide.move.begin", {target:actions.state.contributor.owner,
                                       checkpoint:actions.layers[destination.currentIndex].id})
        }
    }
}
