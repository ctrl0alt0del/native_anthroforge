import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: field
    required property string target
    required property string side
    required property var pins
    required property bool activeTool
    property string selectedId: ""
    readonly property int count: pins.length
    readonly property int index: pins.some(p => p.id === selectedId)
        ? pins.findIndex(p => p.id === selectedId) : count - 1
    readonly property var pin: pins[index] || ({})
    Layout.fillWidth: true
    spacing: Theme.compactGap
    onCountChanged: selectedId = ""

    function edit(action, changes) {
        if (!pin.id) return
        App.runtime.run("tissue.pin", {target: target, side: side, action: action, key: pin.id, changes: changes})
    }
    UiButton {
        objectName: "fieldPins"
        Layout.fillWidth: true
        text: field.activeTool ? "Finish editing field pins" : "Constrained field"
        glyph: field.activeTool ? "done" : "point-add"
        hint: "Add, move or remove pins on this side. Negative lift makes a depression."
        onClicked: {
            if (field.activeTool) App.drawingTools.cancel()
            else App.drawingTools.membraneAction("Add pin", {side: field.side})
        }
    }
    RowLayout {
        visible: field.count > 0
        Layout.fillWidth: true
        UiCombo {
            objectName: "fieldPinChoice"
            Layout.fillWidth: true
            hint: "Choose a numbered field pin"
            model: field.pins.map((p, i) => "Pin " + (i + 1) + "   " + (p.lift_percent > 0 ? "+" : "") + p.lift_percent + "%")
            onModelChanged: currentIndex = Qt.binding(() => field.index)
            onActivated: index => field.selectedId = field.pins[index].id
        }
        ToolIcon {
            objectName: "fieldPinRemove"
            text: "Remove selected pin"
            glyph: "point-remove"
            onClicked: field.edit("remove", {})
        }
    }
    NumericSetting {
        objectName: "fieldLift"
        visible: field.count > 0
        label: "Lift (%)"
        hint: "Change the smoothed height above minimum. Overlapping pins add before paint."
        value: field.pin.lift_percent ?? 0
        minimum: -100
        maximum: 1000
        decimals: 2
        step: 1
        live: false
        onEdited: value => field.edit("update", {lift_percent: value})
    }
    NumericSetting {
        objectName: "fieldSpread"
        visible: field.count > 0
        label: "Spread (mm)"
        hint: "Screening length along the membrane. Larger lengths broaden the effect."
        value: field.pin.spread_mm ?? 12
        minimum: 0.001
        maximum: 10000
        decimals: 3
        step: 0.5
        live: false
        onEdited: value => field.edit("update", {spread_mm: value})
    }
}
