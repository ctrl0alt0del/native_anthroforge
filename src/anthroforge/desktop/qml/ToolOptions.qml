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
            TissueBrushOptions { visible: options.mode === "WEIGHTS" }
            ColumnLayout {
                visible: options.mode === "SPLIT"; Layout.fillWidth: true
                Label { text: "Split at an exact position"; font.weight: Font.DemiBold; color: Theme.text }
                NumericSetting { id: segment; label: "Guide segment"; value: 1; decimals: 0; minimum: 1; maximum: Math.max(1,options.viewport.splitTool.segmentCount); onEdited: number => value = Math.round(number) }
                NumericSetting { id: fraction; label: "Position on segment · %"; value: 50; minimum: 0; maximum: 100; onEdited: number => value = number }
                UiButton { text: "Split here"; enabled: (segment.value > 1 || fraction.value > 0) && (segment.value < options.viewport.splitTool.segmentCount || fraction.value < 100); onClicked: options.viewport.splitTool.cut(segment.value-1,fraction.value/100) }
            }
        }
    }
}
