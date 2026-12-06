import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: editor
    required property var values
    required property string firstLabel
    required property string secondLabel
    property bool editHandles: false
    property var handles: []
    property var samples: values
    signal edited(var values)
    signal handlesEdited(var handles)
    Layout.fillWidth: true
    function change(index, value) {
        const copy = Array.from(values)
        copy[index] = value
        edited(copy)
    }
    function changeHandle(index, mode) {
        const modes = Array.from({length: values.length / 2}, (_, i) => handles[i] || "AUTO")
        modes[index] = mode
        handlesEdited(modes)
    }
    ProfilePlot { samples: editor.samples; knots: editor.values }
    GridLayout {
        Layout.fillWidth: true; columns: editor.editHandles ? 3 : 2
        Label { text: editor.firstLabel; color: Theme.muted; Layout.fillWidth: true }
        Label { text: editor.secondLabel; color: Theme.muted; Layout.fillWidth: true }
        Label { text: "Handle"; visible: editor.editHandles; color: Theme.muted; Layout.fillWidth: true }
        Repeater {
            model: Math.floor(editor.values.length / 2)
            RowLayout {
                id: row
                required property int index
                Layout.columnSpan: editor.editHandles ? 3 : 2; Layout.fillWidth: true
                Repeater {
                    model: [editor.firstLabel, editor.secondLabel]
                    UiNumberField {
                        required property int index
                        required property string modelData
                        Layout.fillWidth: true; Layout.preferredWidth: 60
                        Accessible.name: modelData + " · point " + (row.index + 1)
                        value: editor.values[2 * row.index + index]
                        onEdited: value => editor.change(2 * row.index + index, value)
                    }
                }
                UiCombo {
                    visible: editor.editHandles; Layout.fillWidth: true; Layout.preferredWidth: 94
                    Accessible.name: "Handle · point " + (row.index + 1)
                    enumLabels: true; model: ["AUTO", "VECTOR", "AUTO_CLAMPED"]
                    currentIndex: model.indexOf(editor.handles[row.index] || "AUTO")
                    onActivated: editor.changeHandle(row.index, currentText)
                }
            }
        }
    }
}
