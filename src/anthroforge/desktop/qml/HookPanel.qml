import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// The bottom-bar hook tool's panel (specification_052 §6, Q32): a new hook on the selection's
// hookable elements, or a searchable list of existing hooks to link them to.
Popup {
    id: popup
    property real maximumHeight: 420
    readonly property var elements: App.hookTools.elements
    width: 320; height: Math.min(maximumHeight, contentItem.implicitHeight + 2 * padding); padding: Theme.inset
    onOpened: { search.text = ""; search.forceActiveFocus() }
    background: Rectangle { color: Theme.panel; border.color: Theme.border; radius: Theme.radius }
    Connections { target: App.selection; function onSelectionChanged() { popup.close() } }
    contentItem: ColumnLayout {
        spacing: Theme.gap
        Label { text: "Hook " + App.hookTools.subject; color: Theme.text; font.weight: Font.DemiBold; Layout.fillWidth: true; wrapMode: Text.Wrap }
        UiButton {
            objectName: "newHook"; text: "New hook"; glyph: "plus"; Layout.fillWidth: true
            enabled: popup.elements.length > 0
            onClicked: { App.hookTools.create("Hook"); popup.close() }
        }
        Label { text: "Link to an existing hook"; color: Theme.muted; font.pixelSize: 11; visible: App.hookTools.hooks.length > 0 }
        UiField { id: search; Layout.fillWidth: true; placeholderText: "Search hooks"; visible: App.hookTools.hooks.length > 0; Accessible.name: "Search hooks" }
        ListView {
            id: list
            Layout.fillWidth: true; Layout.preferredHeight: count ? Math.min(contentHeight, 240) : Theme.controlHeight; clip: true; visible: App.hookTools.hooks.length > 0
            model: popup.opened ? App.hookTools.hooks.filter(row => row.name.toLowerCase().includes(search.text.toLowerCase())) : []
            ScrollBar.vertical: ScrollBar {}
            delegate: UiButton {
                required property var modelData
                objectName: "linkHook_" + modelData.name
                width: ListView.view.width - 14; alignLeft: true; flatStyle: true
                text: modelData.linked ? modelData.name + " · linked" : modelData.name
                glyph: modelData.linked ? "done" : "chain"; enabled: !modelData.linked
                onClicked: { App.hookTools.link(modelData.id); popup.close() }
            }
            Label { anchors.centerIn: parent; visible: !list.count && search.text; text: "No matches"; color: Theme.muted }
        }
    }
}
