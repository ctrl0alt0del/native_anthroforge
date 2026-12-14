import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property var state
    readonly property var paintings: state.paintings || []
    readonly property var settings: state.options || ({})
    readonly property var modes: ["directional", "add", "erase", "clearance", "redraw", "start", "end"]
    readonly property var current: paintings.find(p => p.id === state.active) || ({})
    Layout.fillWidth: true
    spacing: Theme.gap
    function set(key, value) {
        const args = {}
        args[key] = value
        App.drawingTools.muscleAction("setting", args)
    }
    function findingText(row) {
        const units = row.kind === "shape" ? App.runtime.state.display_units : "°"
        const scale = row.kind === "shape" ? App.runtime.state.unit_factor : 1
        return "Sampled " + row.kind + "  " + (row.measured / scale).toPrecision(3) + " / "
            + (row.tolerance / scale).toPrecision(3) + " " + units + " · Stroke " + row.stroke
    }
    Label { text: "Paintings"; color: Theme.text; font.weight: Font.DemiBold }
    RowLayout {
        Layout.fillWidth: true
        UiCombo {
            objectName: "musclePaintings"
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            model: panel.paintings.map(p => p.name + " · Layer " + p.number)
            currentIndex: panel.paintings.findIndex(p => p.id === panel.state.active)
            onActivated: i => App.drawingTools.muscleAction("select", {painting:panel.paintings[i].id})
        }
        UiButton {
            text: "Discard"
            flatStyle: true
            enabled: !!panel.state.active
            onClicked: App.drawingTools.muscleAction("discard", {})
        }
    }
    RowLayout {
        Layout.fillWidth: true
        UiField { id: name; Layout.fillWidth: true; placeholderText: "New painting name" }
        UiButton {
            text: "New"
            enabled: !!name.text.trim()
            onClicked: {
                App.drawingTools.muscleAction("new", {name:name.text.trim()})
                name.clear()
            }
        }
    }
    ColumnLayout {
        visible: !!panel.state.active
        Layout.fillWidth: true
        Label {
            text: panel.state.membrane ? "Membrane · " + panel.state.name + " · " + panel.state.count + " Fibers" : "Session draft"
            color: Theme.muted
            Layout.fillWidth: true
            wrapMode: Text.Wrap
        }
        UiCombo {
            objectName: "muscleBrushMode"
            Layout.fillWidth: true
            model: ["Directional", "Perimeter · Add", "Perimeter · Erase", "Fiber clearance",
                    "Redraw direction", "Move start", "Move end"]
            currentIndex: panel.modes.indexOf(panel.settings.mode)
            onActivated: i => panel.set("mode", panel.modes[i])
        }
        UiCombo {
            Layout.fillWidth: true
            visible: ["redraw","start","end"].includes(panel.settings.mode)
            model: (panel.state.strokes || []).map(i => "Stroke " + (i+1))
            currentIndex: (panel.state.strokes || []).indexOf(panel.settings.index)
            onActivated: i => panel.set("index", panel.state.strokes[i])
        }
        NumericSetting {
            label: "Brush width"; objectName: "muscleBrushWidth"
            length: true; live: false; minimum: 0.000001
            value: panel.settings.width || 0.03
            onEdited: v => panel.set("width", v)
        }
        UiCheck {
            visible: panel.settings.mode === "directional"
            text: "Keep Separate"
            checked: !!panel.settings.separate
            onClicked: panel.set("separate", checked)
        }
        NumericSetting {
            label: "Signed clearance"; length: true; live: false
            visible: panel.settings.mode === "clearance"
            value: panel.settings.clearance || 0
            onEdited: v => panel.set("clearance", v)
        }
        Label { text: "Membrane fit"; color: Theme.text; font.weight: Font.DemiBold }
        UiCheck {
            text: "Automatic Fiber count"
            checked: !panel.settings.count
            onClicked: panel.set("count", checked ? 0 : Math.max(2, panel.state.count || 4))
        }
        NumericSetting {
            visible: !!panel.settings.count
            label: "Total Fibers"; minimum: 2; step: 1; decimals: 0; live: false
            value: panel.settings.count || 2
            onEdited: v => panel.set("count", Math.round(v))
        }
        NumericSetting {
            label: "Shape tolerance"; length: true; minimum: 0.000001; live: false
            value: panel.settings.tolerance || 0.001
            onEdited: v => panel.set("tolerance", v)
        }
        NumericSetting {
            label: "Direction tolerance · °"; minimum: 0.01; maximum: 90; live: false
            value: panel.settings.angle || 10
            onEdited: v => panel.set("angle", v)
        }
        Repeater {
            model: panel.state.findings || []
            Label {
                required property var modelData
                Layout.fillWidth: true; wrapMode: Text.Wrap
                text: panel.findingText(modelData)
                color: modelData.missed ? "#ffc17c" : Theme.muted
            }
        }
    }
}
