import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: row
    property var percent
    property int target: 0
    signal edited(real value)
    Layout.fillWidth: true
    GraphEditorValue {
        label: "Faces to keep"; unit: "%"; value: row.percent ?? 15
        visible: row.percent != null; decimals: 1; step: 1; minimum: 0.1; maximum: 99.9
        hint: "Percentage of this stage’s input faces. Reduction retains at least 300 vertices when available."
        onEdited: v => row.edited(v)
    }
    UiButton {
        visible: row.percent == null
        text: "Use percentage"; hint: "Replace the saved face target with 15% retention"
        onClicked: row.edited(15)
    }
    GraphEditorFact { label: "Target faces"; value: row.target.toLocaleString(Qt.locale(), "f", 0) }
}
