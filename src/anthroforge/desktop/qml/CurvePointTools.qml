import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Row {
    id: tools
    required property var viewport
    readonly property var editor: App.authoring.state
    readonly property var member: App.authoring.selectedComponent
    readonly property var curve: (editor.curves || []).find(c => c.id === member.curve) || editor.curves?.[0] || ({})
    readonly property var point: (curve.points || []).find(p => p.id === member.point) || ({})
    spacing: 2
    ToolIcon {
        text: "Insert point"; objectName: "insertCurvePoint"; glyph: "point-add"
        enabled: tools.curve.engine !== "PARAMETRIC" && !App.runtime.state.unpickable_categories.includes("curves")
        onClicked: { tools.viewport.insertPointTool = true; tools.viewport.forceActiveFocus() }
    }
    ToolIcon {
        objectName: "removeCurvePoint"; glyph: "point-remove"; text: "Remove point"; visible: !!tools.point.id && tools.curve.engine !== "PARAMETRIC"
        enabled: (tools.curve.points || []).length > (tools.curve.closed ? 3 : 2)
        onClicked: App.authoring.edit("point.remove", {entity: tools.editor.id, curve: tools.curve.id, point: tools.point.id})
    }
    ToolIcon {
        objectName: "joinCurvePoints"; glyph: "join"; text: tools.point.junction ? "Junction…" : "Join points…"; visible: !!tools.point.id
        onClicked: junction.open()
        Popup {
            id: junction; width: 285; padding: Theme.inset; y: -height - Theme.gap
            background: Rectangle { color: Theme.panel; border.color: Theme.border; radius: Theme.radius }
            contentItem: CurveJunction { curve: tools.curve; point: tools.point; expanded: true }
        }
    }
}
