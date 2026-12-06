import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: overlay
    required property var viewport
    anchors.fill: parent
    readonly property var state: App.imageTools.state
    visible: state.active
    Repeater {
        model: overlay.state.points
        Rectangle {
            required property var modelData
            readonly property point screen: { const camera=overlay.viewport.cameraState, distance=overlay.viewport.distance; return overlay.viewport.projectPoint(...modelData.position); }
            x: screen.x-5; y: screen.y-5; width: 10; height: 10; radius: 5
            color: Theme.accent; border.color: Theme.text
        }
    }
}
