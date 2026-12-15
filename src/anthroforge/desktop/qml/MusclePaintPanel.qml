import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

StageEditor {
    id: panel
    required property var state
    readonly property var paintings: state.paintings || []
    readonly property var settings: state.options || ({})
    readonly property var strokes: state.strokes || []
    readonly property var modes: state.modes || []
    readonly property bool narrow: width < 224
    readonly property bool active: !!state.active
    title: "Muscle Paint"
    modesName: "paintMode"
    choices: [{name:"Brush", icon:"brush"}, {name:"Membrane fit", icon:"sliders"},
              {name:"Paintings", icon:"copy", hint:"Switch, start or discard a painting"}]
    onVisibleChanged: if (visible) choice = active ? "Brush" : "Paintings"
    onActiveChanged: if (visible) choice = active ? "Brush" : "Paintings"

    function set(key, value) {
        const args = {}
        args[key] = value
        App.drawingTools.muscleAction("setting", args)
    }
    function start() {
        if (!name.text.trim()) return
        const previous = state.active
        App.drawingTools.muscleAction("new", {name:name.text.trim()})
        if (state.active === previous) return
        name.clear()
        choice = "Brush"
    }
    function findingText(row) {
        const units = row.kind === "shape" ? App.runtime.state.display_units : "°"
        const scale = row.kind === "shape" ? App.runtime.state.unit_factor : 1
        const result = (row.measured / scale).toPrecision(3)
        const limit = (row.tolerance / scale).toPrecision(3)
        return DisplayNames.label(row.kind) + "  " + result + " / " + limit + " " + units
            + (row.missed ? " · Over limit on stroke " + row.stroke : "")
    }
    Label {
        Layout.fillWidth: true
        visible: !panel.active && panel.current !== "Paintings"
        wrapMode: Text.WordWrap
        color: Theme.muted
        text: "Choose a painting or start a new one in Paintings."
    }
    ColumnLayout {
        visible: panel.active && panel.current === "Brush"
        Layout.fillWidth: true
        spacing: Theme.gap
        UiCombo {
            objectName: "muscleBrushMode"
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            hint: "Brush mode"
            model: panel.modes.map(key => panel.state.labels[key])
            currentIndex: panel.modes.indexOf(panel.settings.mode)
            onActivated: i => panel.set("mode", panel.modes[i])
        }
        NumericSetting {
            objectName: "muscleBrushWidth"
            label: "Brush width"
            stacked: panel.narrow
            length: true
            live: false
            minimum: 0.000001
            value: panel.settings.width || 0.03
            onEdited: v => panel.set("width", v)
        }
        UiCheck {
            objectName: "muscleSeparate"
            visible: panel.settings.mode === "directional"
            Layout.fillWidth: true
            text: "Keep separate"
            hint: "Keep this stroke separate from overlapping strokes."
            checked: !!panel.settings.separate
            onClicked: panel.set("separate", checked)
        }
        NumericSetting {
            objectName: "muscleClearance"
            visible: panel.settings.mode === "clearance"
            label: "Clearance"
            hint: "Positive values raise the Fiber. Negative values lower it."
            stacked: panel.narrow
            length: true
            live: false
            value: panel.settings.clearance || 0
            onEdited: v => panel.set("clearance", v)
        }
        UiCombo {
            objectName: "muscleStroke"
            visible: ["redraw","start","end"].includes(panel.settings.mode)
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            hint: "Stroke to edit"
            model: panel.strokes.map(i => "Stroke " + (i+1))
            currentIndex: panel.strokes.indexOf(panel.settings.index)
            onActivated: i => panel.set("index", panel.strokes[i])
        }
    }
    ColumnLayout {
        visible: panel.active && panel.current === "Membrane fit"
        Layout.fillWidth: true
        spacing: Theme.gap
        UiCheck {
            objectName: "muscleAutoCount"
            text: "Auto Fiber count"
            hint: "Turn off to set an exact total across the main sheet and branches."
            Layout.fillWidth: true
            checked: !panel.settings.count
            onClicked: panel.set("count", checked ? 0 : Math.max(2, panel.state.count || 4))
        }
        NumericSetting {
            objectName: "muscleFiberCount"
            visible: !!panel.settings.count
            label: "Total Fibers"
            stacked: panel.narrow
            minimum: 2
            step: 1
            decimals: 0
            live: false
            value: panel.settings.count || 2
            onEdited: v => panel.set("count", Math.round(v))
        }
        NumericSetting {
            objectName: "muscleShapeTolerance"
            label: "Shape tolerance"
            stacked: panel.narrow
            length: true
            minimum: 0.000001
            live: false
            value: panel.settings.tolerance || 0.001
            onEdited: v => panel.set("tolerance", v)
        }
        NumericSetting {
            objectName: "muscleAngleTolerance"
            label: "Direction tolerance · °"
            stacked: panel.narrow
            minimum: 0.01
            maximum: 90
            decimals: 2
            live: false
            value: panel.settings.angle || 10
            onEdited: v => panel.set("angle", v)
        }
        Label {
            visible: !!panel.state.findings?.length
            Layout.topMargin: Theme.gap
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: "Sampled error / limit"
            font.weight: Font.DemiBold
            color: Theme.text
        }
        Repeater {
            model: panel.state.findings || []
            Label {
                required property var modelData
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                text: panel.findingText(modelData)
                color: modelData.missed ? Theme.accent : Theme.muted
            }
        }
    }
    ColumnLayout {
        visible: panel.current === "Paintings"
        Layout.fillWidth: true
        spacing: Theme.gap
        UiCombo {
            objectName: "musclePaintings"
            visible: panel.paintings.length > 0
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            hint: "Choose a painting"
            model: panel.paintings.map(p => p.name + " · Checkpoint " + (p.number + 1))
            currentIndex: panel.paintings.findIndex(p => p.id === panel.state.active)
            displayText: currentIndex < 0 ? "Choose a painting" : currentText
            onActivated: i => {
                App.drawingTools.muscleAction("select", {painting:panel.paintings[i].id})
                panel.choice = "Brush"
            }
        }
        UiButton {
            objectName: "discardMusclePainting"
            visible: panel.active
            Layout.fillWidth: true
            text: "Discard draft"
            hint: "Keep the generated Membrane and Fibers."
            flatStyle: true
            glyph: "delete"
            onClicked: App.drawingTools.muscleAction("discard", {})
        }
        UiField {
            id: name
            objectName: "musclePaintingName"
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            Layout.topMargin: panel.paintings.length ? Theme.gap : 0
            placeholderText: "Painting name"
            Accessible.name: placeholderText
            onAccepted: panel.start()
        }
        UiButton {
            objectName: "newMusclePainting"
            Layout.fillWidth: true
            glyph: "plus"
            text: "New painting"
            enabled: !!name.text.trim()
            onClicked: panel.start()
        }
    }
}
