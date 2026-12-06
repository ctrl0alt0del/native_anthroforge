import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property string fieldName
    readonly property var tool: App.tissuePainting
    readonly property bool painting: tool.state.active && tool.state.name===fieldName && tool.state.domain==="paint"
    Layout.fillWidth: true
    UiButton {
        objectName: "tissueFieldPaint"; text: panel.painting ? "Finish painting" : "Paint field"
        Layout.fillWidth: true; checkable: true; checked: panel.painting
        onClicked: { if(panel.painting) panel.tool.cancel(); else panel.tool.begin(panel.fieldName); }
    }
}
