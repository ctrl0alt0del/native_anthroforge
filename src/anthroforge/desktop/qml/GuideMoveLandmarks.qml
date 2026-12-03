import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: editor
    required property var move
    property var corrections: ({})
    readonly property var entries: listLandmarks(move.landmarks || {})
    function listLandmarks(sources) {
        const result = []
        Object.keys(sources).forEach(source => Object.keys(sources[source]).forEach(key =>
            result.push({source:source, key:key, xyz:sources[source][key]})))
        return result
    }
    readonly property var entry: entries[landmark.currentIndex]
    readonly property var xyz: entry ? (corrections[entry.source]?.[entry.key] || entry.xyz) : []
    Layout.fillWidth: true
    UiCombo {
        id: landmark
        Layout.fillWidth: true
        model: editor.entries.map(e => (editor.move.names?.[e.source] || e.source) +
               (e.key ? " · " + e.key.slice(0,8) : ""))
    }
    RowLayout {
        Repeater {
            model: ["X", "Y", "Z"]
            TextField {
                id: coordinate
                required property int index
                required property string modelData
                placeholderText: modelData
                Layout.fillWidth: true
                validator: DoubleValidator { locale: "C" }
                text: editor.xyz.length ? Number(editor.xyz[index]).toString() : ""
                onEditingFinished: {
                    if (!editor.entry || !acceptableInput) return;
                    const e = editor.entry, v = editor.xyz.slice();
                    v[index] = Number(text);
                    editor.corrections = Object.assign({}, editor.corrections, {
                        [e.source]: Object.assign({}, editor.corrections[e.source], {[e.key]: v})
                    });
                }
            }
        }
    }
}
