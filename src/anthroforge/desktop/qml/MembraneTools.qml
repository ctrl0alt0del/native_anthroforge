import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: tools
    readonly property var sheet: App.drawingTools.state.membrane || ({})
    readonly property bool reviewing: !!sheet.review?.ready
    readonly property var groups: [["Grab", "Insert", "Delete", "Redraw", "Hole", "Remove hole"],
        ["Add", "Erase", "Smooth"], ["Arrow", "Move node", "Reverse", "Remove branch", "Delete arrow"],
        ["Thickness", "Erase thickness"]]
    readonly property int group: Math.max(0, groups.findIndex(g => g.includes(sheet.action)))
    signal optionsRequested()
    spacing: Theme.compactGap
    UiCombo {
        visible: !tools.reviewing
        objectName: "membraneCategory"
        Layout.minimumWidth: 64
        Layout.preferredWidth: 106
        Layout.fillWidth: true
        model: tools.sheet.tissue ? ["Outline", "Brush", "Direction", "Thickness"] : ["Outline", "Brush", "Direction"]
        currentIndex: tools.group
        hint: "Membrane tool group"
        onActivated: index => App.drawingTools.membraneAction(tools.groups[index][0], {})
    }
    UiCombo {
        visible: !tools.reviewing
        objectName: "membraneAction"
        Layout.minimumWidth: 66
        Layout.preferredWidth: 134
        Layout.fillWidth: true
        model: tools.group === 3 ? ["Paint", "Erase"] : tools.groups[tools.group]
        currentIndex: tools.groups[tools.group].indexOf(tools.sheet.action)
        hint: tools.sheet.action || currentText
        onActivated: index => App.drawingTools.membraneAction(tools.groups[tools.group][index], {})
    }
    ToolIcon {
        visible: !tools.reviewing && tools.group !== 2 && (tools.group !== 0 || tools.sheet.action === "Grab")
        glyph: "sliders"
        text: "Brush and falloff settings"
        onClicked: tools.optionsRequested()
    }
    ToolIcon {
        visible: !tools.reviewing
        objectName: "finishMembrane"
        glyph: "done"
        text: "Finish editing Membrane"
        primary: true
        onClicked: App.drawingTools.cancel()
    }
}
