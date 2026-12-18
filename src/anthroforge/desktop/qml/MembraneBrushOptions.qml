import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: brush
    readonly property var sheet: App.drawingTools.state.membrane || ({})
    readonly property bool thickness: ["Thickness", "Erase thickness"].includes(sheet.action)
    Layout.fillWidth: true
    spacing: Theme.gap
    UiCheck {
        text: "Move one point"
        visible: brush.sheet.action === "Grab"
        checked: !!brush.sheet.single
        onClicked: App.drawingTools.membraneAction("", {single:checked})
    }
    NumericSetting {
        label: "Radius (mm)"
        visible: brush.sheet.action !== "Grab" || !brush.sheet.single
        value: brush.sheet.radius_mm || 40
        decimals: 2
        minimum: 0.01
        live: false
        onEdited: value => App.drawingTools.membraneAction("", {radius_mm:value})
    }
    UiCombo {
        objectName: "membraneBrushSide"
        Layout.fillWidth: true
        visible: brush.thickness && !!App.selection.selectedData.tissue_settings?.both_sides
        model: ["Side A", "Side B"]
        currentIndex: brush.sheet.side === "b" ? 1 : 0
        onActivated: index => App.drawingTools.membraneAction("", {side:index ? "b" : "a"})
    }
    NumericSetting {
        label: "Correction (mm)"
        visible: brush.sheet.action === "Thickness"
        value: brush.sheet.amount_mm || 0
        decimals: 2
        live: false
        onEdited: value => App.drawingTools.membraneAction("", {amount_mm:value})
    }
}
