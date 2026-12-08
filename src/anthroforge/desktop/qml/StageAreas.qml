import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Pane {
    id: areas
    required property string page
    required property string stage
    signal chosen(string page)
    component TrayTool: ToolIcon {
        implicitWidth: areas.width < 228 ? 26 : 36
        glyphSize: areas.width < 228 ? 16 : 20
    }
    Layout.fillWidth: true; padding: Theme.compactGap
    background: Rectangle { color: Theme.header; radius: Theme.radius }
    contentItem: RowLayout {
        spacing: 2
        Label {
            text: ({"Guide":"Guide surface","Shortcuts":areas.width < 220 ? "Controls" : "Model controls","Skin":"Final skin"})[areas.page] || (areas.stage === "Skin" ? "Skin settings" : "Guide & controls")
            Layout.fillWidth: true; Layout.minimumWidth: 0; Layout.leftMargin: Theme.compactGap; elide: Text.ElideRight
            color: Theme.text; font.weight: Font.DemiBold
        }
        TrayTool { visible: areas.stage !== "Skin"; objectName: "openGuideLayers"; text: "Guide surface"; glyph: "guide-layers"; checked: areas.page === "Guide"; onClicked: areas.chosen("Guide") }
        TrayTool { visible: areas.stage !== "Skin"; objectName: "openModelControls"; text: "Model controls"; glyph: "sliders"; checked: areas.page === "Shortcuts"; onClicked: areas.chosen("Shortcuts") }
        TrayTool { visible: areas.stage === "Skin" && !areas.page; text: "Open final skin"; glyph: "shell"; onClicked: areas.chosen("Skin") }
        TrayTool { visible: !!areas.page; objectName: "openObjects"; text: "Close stage tools"; glyph: "close"; onClicked: areas.chosen("Shape") }
    }
}
