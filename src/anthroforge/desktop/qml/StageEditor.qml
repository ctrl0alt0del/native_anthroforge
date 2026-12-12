import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Pane {
    id: editor
    required property string title
    required property string modesName
    required property var choices
    property string stateKey: ""
    property bool expanded: !stateKey
    property bool restored: false
    property alias choice: modes.choice
    readonly property alias current: modes.current
    default property alias fields: body.data
    Layout.fillWidth: true; padding: 1
    background: Rectangle { radius: Theme.radius + 3; color: Theme.canvas; border.color: Theme.border }
    Component.onCompleted: {
        if (stateKey) expanded = App.workbench.expanded(stateKey, false)
        restored = true
    }
    onExpandedChanged: if (restored && stateKey) App.workbench.setExpanded(stateKey, expanded)
    contentItem: ColumnLayout {
        spacing: 0
        Pane {
            Layout.fillWidth: true; padding: Theme.compactGap
            background: Rectangle { radius: Theme.radius + 2; color: Theme.header }
            contentItem: GridLayout {
                columns: editor.expanded && editor.width < modes.implicitWidth + Math.max(96, caption.implicitWidth) ? 1 : 2
                columnSpacing: Theme.compactGap; rowSpacing: Theme.compactGap
                UiButton {
                    id: caption
                    visible: !!editor.stateKey; objectName: editor.title + "Toggle"
                    text: editor.expanded ? modes.current : editor.title
                    hint: (editor.expanded ? "Collapse " : "Expand ") + editor.title.toLowerCase()
                    flatStyle: true; alignLeft: true; Layout.fillWidth: true
                    glyph: editor.expanded ? "chevron-down" : "chevron-right"; font.weight: Font.DemiBold
                    onClicked: editor.expanded = !editor.expanded
                }
                Label {
                    visible: !editor.stateKey; text: modes.current; color: Theme.text; font.weight: Font.DemiBold
                    Layout.fillWidth: true; Layout.minimumWidth: 0; Layout.leftMargin: Theme.gap; elide: Text.ElideRight
                }
                EditorModes {
                    id: modes; objectName: editor.modesName; choices: editor.choices
                    visible: editor.expanded; showName: false; compact: editor.width < 220
                    Layout.alignment: Qt.AlignLeft
                }
            }
        }
        ColumnLayout {
            id: body; Layout.fillWidth: true; Layout.margins: Theme.inset
            visible: editor.expanded; spacing: Theme.gap
        }
    }
}
