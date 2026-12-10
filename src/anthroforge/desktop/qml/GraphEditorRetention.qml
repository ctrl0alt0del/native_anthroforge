import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: row
    property var percent
    property int target: 0
    property int inputVertices: 0
    property int inputFaces: 0
    signal edited(real value)
    Layout.fillWidth: true
    readonly property real preview: slider.pressed ? slider.value : (percent ?? 15)
    readonly property int vertices: inputVertices && preview > 0 ? App.graphEditor.targetVertices(inputVertices, inputFaces, preview) : 0
    GraphEditorFact {
        visible: row.percent != null
        label: "Faces to keep"
        value: row.preview.toLocaleString(Qt.locale(), "f", 1) + " %"
    }
    Slider {
        id: slider
        objectName: "boneRetentionSlider"
        visible: row.percent != null; Layout.fillWidth: true
        Accessible.name: "Faces to keep, percent"
        from: 0.1; to: 99.9; stepSize: 0.1
        value: row.percent ?? 15
        onMoved: if (!pressed) commit()
        onPressedChanged: if (!pressed) commit()
        function commit() {
            if (row.percent != null && Math.abs(value - row.percent) > 0.001)
                row.edited(value)
            Qt.callLater(() => { if (!slider.pressed) slider.value = row.percent ?? 15 })
        }
        Connections {
            target: row
            function onPercentChanged() { slider.value = row.percent ?? 15 }
        }
    }
    GraphEditorFact {
        visible: row.percent != null
        label: "Target vertices"; value: row.vertices.toLocaleString(Qt.locale(), "f", 0)
    }
    UiButton {
        visible: row.percent == null
        text: "Use percentage"; hint: "Replace the saved face target with 15% retention"
        onClicked: row.edited(15)
    }
    GraphEditorFact {
        label: "Target faces"
        value: (row.percent == null ? row.target : row.inputFaces - 2 * (row.inputVertices - row.vertices)).toLocaleString(Qt.locale(), "f", 0)
    }
}
