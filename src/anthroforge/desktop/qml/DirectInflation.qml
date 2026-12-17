import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Layouts

ColumnLayout {
    id: editor
    required property string target
    required property string part
    required property string side
    required property var settings
    required property bool previewing
    signal edited(string key, real value)
    Layout.fillWidth: true
    spacing: Theme.gap

    readonly property var edge: ({
        key: "edge_width", label: "Edge width", length: true, min: 0.000001, max: 1000,
        hint: "Distance from the rim where the edge taper reaches full depth."
    })
    readonly property var controls: ({
        EDGE_BAND: [edge],
        BETA: [edge,
            {key: "peak", label: "Belly position", min: 0.0001, max: 0.9999,
             hint: "Fraction along the arrow, from tail to tip."},
            {key: "concentration", label: "Concentration", min: 0.0001, max: 1000,
             hint: "Raise this value to concentrate thickness near the belly."}],
        SUPERELLIPSE: [
            {key: "apex", label: "Side offset", min: -0.9999, max: 0.9999,
             hint: "Move the highest point across the strip. Zero centres the section."},
            {key: "section_exponent", label: "Section exponent", min: 1, max: 1000,
             hint: "Use 2 for an ellipse. Higher values broaden the top."}],
        SCREENED_POISSON: [
            {key: "screen_length", label: "Screen length", length: true, min: 0.000001, max: 1000,
             hint: "Increase how far the boundary limits thickness inside the sheet."}]
    })

    Repeater {
        model: editor.visible ? editor.controls[editor.settings.mode] || [] : []
        NumericSetting {
            required property var modelData
            objectName: "tissue_" + modelData.key
            propertyReference: ({target: editor.target,
                path: ["parts", "@" + editor.part, editor.side, "inflation", modelData.key]})
            label: modelData.label
            hint: modelData.hint
            live: !editor.previewing
            length: !!modelData.length
            decimals: !length ? 4 : value / unitFactor < 0.000001 ? 12 : 6
            minimum: modelData.min
            maximum: modelData.max
            value: editor.settings[modelData.key] ?? 0
            onEdited: value => editor.edited(modelData.key, value)
        }
    }
}
