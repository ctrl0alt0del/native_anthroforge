import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property var batch
    required property bool compact
    signal configure(var fields)
    readonly property var presets: ["General", "Hands", "Feet"]
    Layout.fillWidth: true
    spacing: Theme.compactGap

    function fields(smoothing) {
        return smoothing ? [["sigma","Gaussian σ · cells",0.1],["radius","Radius factor",0.1],
                            ["iterations","Iterations",1],["relaxation","Relaxation",0.01]]
                         : [["pitch","Voxel pitch · mm",0.1],["level","Contour level",0.01],
                            ["density","Vertices / cm²",0.1],["edge","Target edge · mm",0.1]]
    }
    component Parameter: NumericSetting {
        required property var modelData
        readonly property string key: modelData[0]
        objectName: "batch_" + key; live: false
        label: modelData[1]; step: modelData[2]
        stacked: panel.compact
        minimum: key === "iterations" || key === "relaxation" ? 0 : 0.001
        maximum: key === "level" ? 0.999 : key === "relaxation" ? 1 : Infinity
        decimals: key === "iterations" ? 0 : 3
        value: panel.batch?.surface[key] ?? 0
        onEdited: value => panel.configure({surface:{[key]: decimals ? value : Math.round(value)}})
    }
    GridLayout {
        Layout.fillWidth: true
        columns: panel.compact ? 1 : 2
        rowSpacing: Theme.compactGap
        columnSpacing: Theme.gap
        Label {
            text: panel.batch?.modified ? "Modified" : "Preset"
            color: Theme.muted
        }
        RowLayout {
            Layout.fillWidth: true
            spacing: Theme.compactGap
            UiCombo {
                objectName: "batchPreset"
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                model: panel.presets
                Accessible.name: "Surface preset · " + currentText
                currentIndex: panel.presets.indexOf(panel.batch?.preset || "")
                onActivated: panel.configure({preset:currentText})
            }
            ToolIcon {
                objectName: "resetBatchPreset"
                visible: !!panel.batch?.modified
                implicitWidth: Theme.controlHeight
                implicitHeight: Theme.controlHeight
                text: "Reset to " + (panel.batch?.preset || "") + " preset"
                glyph: "undo"
                onClicked: panel.configure({preset:panel.batch.preset})
            }
        }
    }
    Repeater { model: panel.fields(false); delegate: Parameter {} }
    UiSection {
        title: "Smoothing"; expanded: false
        Repeater { model: panel.fields(true); delegate: Parameter {} }
    }
}
