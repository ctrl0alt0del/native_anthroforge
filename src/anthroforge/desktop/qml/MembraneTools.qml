import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls

Flow {
    id: tools
    readonly property var sheet: App.drawingTools.state.membrane || ({})
    readonly property var review: sheet.review || ({})
    readonly property bool reviewing: !!review.token
    readonly property var groups: [
        [["Grab", "move"], ["Insert", "point-add"], ["Delete", "point-remove"], ["Redraw", "redraw"],
         ["Hole", "hole-add"], ["Remove hole", "hole-remove"]],
        [["Add", "brush"], ["Erase", "erase"], ["Smooth", "smooth"]],
        [["Arrow", "arrow-draw"], ["Move node", "curve-points"], ["Reverse", "arrow-reverse"],
         ["Remove branch", "arrow-prune"], ["Delete arrow", "arrow-delete"]],
        [["Thickness", "brush", "Paint thickness"], ["Erase thickness", "erase"]],
        [["Add pin", "point-add"], ["Move pin", "move"], ["Remove pin", "point-remove"]]
    ]
    readonly property int group: Math.max(0, groups.findIndex(g => g.some(item => item[0] === sheet.action)))
    signal optionsRequested()
    spacing: Theme.compactGap
    UiButton {
        visible: tools.reviewing && !!tools.review.away
        objectName: "returnToMembrane"
        text: "Review " + (tools.review.name || "Membrane")
        glyph: "target"
        width: Math.min(implicitWidth, tools.width)
        onClicked: App.selection.select(tools.sheet.target)
    }
    UiCombo {
        visible: !tools.reviewing
        objectName: "membraneCategory"
        width: 112
        model: tools.sheet.tissue ? ["Outline", "Brush", "Direction", "Thickness", "Field pins"] : ["Outline", "Brush", "Direction"]
        onModelChanged: currentIndex = Qt.binding(() => tools.group)
        hint: "Membrane tool group"
        onActivated: index => App.drawingTools.membraneAction(tools.groups[index][0][0], {})
    }
    Repeater {
        model: tools.reviewing ? [] : tools.groups[tools.group]
        delegate: ToolIcon {
            required property var modelData
            objectName: "membraneAction-" + modelData[0]
            text: modelData[2] || modelData[0]
            glyph: modelData[1]
            checkable: true
            autoExclusive: true
            checked: tools.sheet.action === modelData[0]
            onClicked: App.drawingTools.membraneAction(modelData[0], {})
        }
    }
    ToolIcon {
        visible: !tools.reviewing && tools.group !== 2 && tools.group !== 4 && (tools.group !== 0 || tools.sheet.action === "Grab")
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
