import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Popup {
    id: options
    required property var viewport
    required property var keyboard
    required property string mode
    readonly property var corrections: landmarks.corrections
    padding: Theme.inset; width: Math.min(320,viewport.width)
    height: Math.min(viewport.height, content.implicitHeight + 2 * padding)
    onModeChanged: close()
    onOpened: { segment.value = 1; fraction.value = 50 }
    background: Rectangle { color: Theme.panel; border.color: Theme.border; radius: Theme.radius }
    contentItem: UiScrollView {
        id: scroll; contentWidth: availableWidth; clip: true
        ColumnLayout {
            id: content; width: scroll.availableWidth; spacing: Theme.gap
            DrawingSettings { Layout.fillWidth: true; visible: ["DRAW","POINTS","BRANCH","CURSOR"].includes(options.mode); keyboard: options.keyboard }
            GuideMoveLandmarks {
                id: landmarks; move: App.skinPanel.state.move || ({})
                visible: options.mode === "LAYER_MOVE"
                onMoveChanged: if (!move.phase || move.phase === "idle") corrections = ({})
            }
            MembraneBrushOptions { visible: options.mode === "MEMBRANE_EDIT" }
            TissueBrushOptions { visible: options.mode === "WEIGHTS" }
        }
    }
}
