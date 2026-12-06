import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: editor
    required property var values
    required property string bulkLabel
    property int chosenIndex: 0
    signal edited(var weights)
    Layout.fillWidth: true
    function setWeight(value) {
        const result = Array.from(values)
        if (chosenIndex >= result.length) return
        result[chosenIndex] = value
        edited(result)
    }
    onValuesChanged: chosenIndex = Math.min(chosenIndex,Math.max(0,values.length-1))
    RowLayout {
        visible: editor.values.length > 0; Layout.fillWidth: true
        Label { text: "Index"; color: Theme.muted }
        UiNumberField {
            Accessible.name: "Weight index"; value: editor.chosenIndex; minimum: 0; maximum: editor.values.length-1
            decimals: 0; step: 1; live: false; Layout.fillWidth: true; onEdited: n => editor.chosenIndex = Math.round(n)
        }
        Label { text: "Weight"; color: Theme.muted }
        UiNumberField {
            Accessible.name: "Weight at index " + editor.chosenIndex; value: editor.values[editor.chosenIndex] ?? 0
            minimum: 0; maximum: 1; live: false; Layout.fillWidth: true; onEdited: n => editor.setWeight(n)
        }
    }
    UiField {
        id: bulk; Layout.fillWidth: true; Accessible.name: editor.bulkLabel; placeholderText: editor.bulkLabel
        Binding { target: bulk; property: "text"; when: !bulk.activeFocus; value: editor.values.join(", ") }
        onEditingFinished: {
            const parts = text.trim() ? text.split(",").map(v => v.trim()) : []
            if (parts.join(", ") !== editor.values.join(", ")) editor.edited(parts.map(Number))
        }
    }
}
