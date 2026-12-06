import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Pane {
    id: connections
    required property var selected
    required property var links
    required property var guide
    visible: links.length > 0 || !!guide.id
    Layout.fillWidth: true; padding: Theme.inset
    background: Rectangle { color: Theme.field; radius: Theme.radius }
    function follow(row) { App.selection.select(row.owner || row.id) }
    contentItem: ColumnLayout {
        spacing: 2
        Label { text: "Connections"; font.weight: Font.DemiBold; color: Theme.text; Layout.bottomMargin: 3 }
        GridLayout {
            Layout.fillWidth: true; columns: 2; columnSpacing: Theme.gap; rowSpacing: 0
            Label { visible: !!connections.guide.id; text: "Guide"; color: Theme.muted }
            UiButton {
                visible: !!connections.guide.id; Layout.fillWidth: true; alignLeft: true; flatStyle: true
                glyph: "curve-points"; text: connections.guide.name || "Select guide"
                hint: "Select the guide curve"; onClicked: App.selection.select(connections.guide.id)
            }
            Label { visible: connections.links.length > 0; text: connections.selected.is_control ? "Affects" : "Used by"; color: Theme.muted }
            UiButton {
                visible: connections.links.length > 0; Layout.fillWidth: true; alignLeft: true; flatStyle: true
                text: connections.links.length === 1 ? connections.links[0].name : connections.links.length + " objects"
                glyph: connections.links.length > 1 ? "chevron-down" : "target"
                onClicked: connections.links.length === 1 ? connections.follow(connections.links[0]) : owners.open()
                UiMenu {
                    id: owners
                    Repeater {
                        model: connections.links
                        UiMenuItem { required property var modelData; text: modelData.name; onTriggered: connections.follow(modelData) }
                    }
                }
            }
        }
    }
}
