import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls

Column {
    id: readout
    readonly property var drawing: App.drawingTools.state
    readonly property var paint: drawing.muscle || ({})
    readonly property var active: paint.paintings?.find(p => p.id === paint.active)
    visible: drawing.mode === "MUSCLE_PAINT"
    spacing: Theme.compactGap

    function summary() {
        if (!active) return ""
        const options = paint.options
        const width = Number((options.width / App.runtime.state.unit_factor).toPrecision(4))
        const brush = paint.labels[options.mode] + " · " + width + " " + App.runtime.state.display_units
        const count = paint.membrane ? " · " + paint.count + " Fibers" : ""
        return active.name + " · Checkpoint " + (active.number + 1) + " · " + brush + count
    }
    function feedback() {
        if (!visible) return ""
        if (paint.pending) return "Working on the drawing checkpoint…"
        if (paint.error || paint.correction) return paint.error || paint.correction
        if (!active) return "Choose or start a painting."
        if (!paint.strokes.length) return "Drag on the guide to paint a direction."
        if (["start","end"].includes(paint.options.mode)) return "Drag from the selected end along the guide."
        if (paint.findings.some(row => row.missed)) return "Review sampled errors in Membrane fit."
        if (paint.membrane && paint.changed) return "Update the Membrane to apply your edits."
        return ""
    }
    Label {
        objectName: "musclePaintSummary"
        width: parent.width
        visible: !!text
        text: readout.summary()
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        font.pixelSize: 11
        color: Theme.text
    }
    Label {
        objectName: "musclePaintFeedback"
        readonly property bool warning: !!(readout.paint.error || readout.paint.correction)
        width: Math.min(parent.width, implicitWidth)
        padding: warning ? Theme.compactGap : 0
        visible: !!text
        text: readout.feedback()
        textFormat: Text.PlainText
        wrapMode: Text.Wrap
        font.pixelSize: 11
        color: warning ? Theme.accent : Theme.muted
        background: Rectangle {
            visible: parent.warning
            color: Theme.canvas
            radius: Theme.radius
        }
    }
}
