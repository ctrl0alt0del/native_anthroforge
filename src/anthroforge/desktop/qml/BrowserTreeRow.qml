import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: row
    required property var entry
    required property bool selected
    required property bool focused
    signal activated(int modifiers)
    signal toggleRequested()
    signal optionsRequested(var anchor)
    readonly property var node: entry.node
    readonly property bool folder: node.role === "folder"
    readonly property bool rootOwner: !entry.depth && !folder
    readonly property int indent: Math.min(54, entry.depth * 11)
    Accessible.role: Accessible.TreeItem
    Accessible.name: node.name; Accessible.selectable: !!node.id; Accessible.selected: selected
    Accessible.onPressAction: activated(Qt.NoModifier)
    height: rootOwner ? 34 : folder ? 27 : 29; radius: Theme.radius
    color: selected ? Theme.selection : hover.hovered ? Theme.hover : rootOwner ? Theme.header : "transparent"
    border.color: focused ? Theme.focus : selected ? Theme.selectionBorder : "transparent"
    HoverHandler { id: hover }
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.LeftButton | Qt.RightButton; onClicked: mouse => { if (mouse.button === Qt.RightButton && row.node.id) row.optionsRequested(this); else row.activated(mouse.modifiers) } }
    Rectangle { visible: row.entry.depth > 0; x: row.indent - 4; height: parent.height; width: 1; color: Theme.border; opacity: 0.65 }
    RowLayout {
        anchors.fill: parent; anchors.leftMargin: row.indent + 2; anchors.rightMargin: 5; spacing: 4
        ToolIcon {
            objectName: "expand_" + row.node.key; implicitWidth: 16; implicitHeight: 24; glyphSize: 12
            enabled: !!row.node.children.length; opacity: enabled ? 0.9 : 0
            glyph: row.entry.open ? "chevron-down" : "chevron-right"; text: (row.entry.open ? "Collapse " : "Expand ") + row.node.name
            onClicked: row.toggleRequested()
        }
        Image { source: "icons/" + (row.folder ? "folder" : row.node.role === "owner" ? "mesh" : ({"CURVE":"curve-points","FIBER":"fiber-add","HOOK":"chain","IMAGE":"image"})[row.node.kind] || "target") + ".svg"; sourceSize: Qt.size(14,14); opacity: row.folder ? 0.55 : 0.9 }
        Label {
            text: row.node.name; Layout.fillWidth: true; Layout.minimumWidth: 0; elide: Text.ElideRight
            font.pixelSize: row.folder ? 11 : 12; font.weight: row.rootOwner ? Font.DemiBold : Font.Normal
            color: row.selected ? Theme.accent : row.folder || row.node.readonly ? Theme.muted : Theme.text
            ToolTip.visible: hover.hovered && (truncated || row.node.role === "object")
            ToolTip.text: [text, row.node.kind, row.node.status === "pending" ? "Pending" : ""].filter(Boolean).join(" · "); ToolTip.delay: 500
        }
        Label { visible: row.folder; text: row.node.children.length; font.pixelSize: 11; color: Theme.muted }
        ToolIcon {
            readonly property bool shown: App.graphDisplay.shownIds.includes(row.node.id)
            objectName: "graphToggle_" + row.node.key; visible: row.node.graph; implicitWidth: 23; implicitHeight: 24; glyphSize: 14
            glyph: "curve-branch"; checked: shown; opacity: shown || hover.hovered || row.selected ? 0.95 : 0.45
            text: shown ? "Hide graph in viewport" : "Show graph in viewport"
            onClicked: App.graphDisplay.toggle(row.node.id)
        }
        ToolIcon { objectName: "rowOptions_" + row.node.key; visible: row.node.role === "owner" && (row.selected || hover.hovered); text: "Object options"; glyph: "more"; implicitWidth: 23; implicitHeight: 24; glyphSize: 15; onClicked: row.optionsRequested(this) }
    }
}
