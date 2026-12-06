import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    property var adapter: App.shortcutPanel
    enabled: !App.selection.selectedData.mirror_source
    property bool allObjects: false
    property bool choosing: false
    property bool editing: !!adapter.editing.details.id
    spacing: Theme.inset
    function refresh() { adapter.configure(visible, allObjects, search.text); }
    onVisibleChanged: refresh()
    onAllObjectsChanged: refresh()
    Component.onCompleted: refresh()
    RowLayout {
        Layout.fillWidth: true
        UiButton { text: "For selection"; Layout.fillWidth: true; checked: !panel.allObjects; onClicked: panel.allObjects=false }
        UiButton { text: "Whole project"; Layout.fillWidth: true; checked: panel.allObjects; onClicked: panel.allObjects=true }
    }
    UiField { id: search; visible: !panel.editing; Layout.fillWidth: true; placeholderText: "Search model controls"; onTextChanged: panel.refresh() }
    RowLayout {
        visible: !panel.editing; Layout.fillWidth: true
        UiButton {
            text: panel.choosing ? "Close list" : "Add property…"; Layout.fillWidth: true
            onClicked: { panel.choosing=!panel.choosing; if(panel.choosing) panel.adapter.discover(""); }
        }
    }
    ColumnLayout {
        visible: panel.choosing && !panel.editing; Layout.fillWidth: true; spacing: 4
        UiField { Layout.fillWidth: true; placeholderText: "Find a numerical property"; onTextChanged: panel.adapter.discover(text) }
        ListView {
            Layout.fillWidth: true; Layout.preferredHeight: 210; clip: true
            model: panel.adapter.properties
            ScrollBar.vertical: ScrollBar {}
            delegate: UiCheck {
                required property string label
                required property var reference
                required property bool exposed
                width: ListView.view.width; text: label; checked: exposed
                onClicked: panel.adapter.expose(reference, "", checked)
            }
        }
    }
    UiSection {
        visible: !panel.editing
        title: "Advanced controls"; stateKey: "shortcuts/advanced"; expanded: false
        UiButton { text: "New driver"; Layout.fillWidth: true; onClicked: { panel.allObjects=true; panel.adapter.createDriver(); } }
    }
    ListView {
        id: list; objectName: "shortcutList"; Layout.fillWidth: true; Layout.fillHeight: true
        property string dropKey: ""
        property bool dropAfter: false
        visible: !panel.editing
        clip: true; spacing: 12; model: panel.adapter.rows
        ScrollBar.vertical: ScrollBar {}
        delegate: ColumnLayout {
            id: row
            required property string key
            required property string kind
            required property string label
            required property var reference
            required property var values
            required property string numericType
            required property string dimension
            required property bool writable
            required property string reason
            required property string ownerLabel
            required property string statusText
            required property string geometryText
            width: ListView.view.width; spacing: 4
            RowLayout {
                Layout.fillWidth: true
                UiListReorderHandle {
                    objectName: "reorderShortcut"+row.key; view: list; key: row.key
                    onPlaced: (target,after) => panel.adapter.place(row.key,target,after)
                }
                Label { text: row.label; Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text }
                UiButton { glyph: "more"; flatStyle: true; hint: "Shortcut options"; onClicked: options.open() }
                UiButton { objectName: "shortcutStatus_"+row.key; text: row.statusText.startsWith("Failed") ? "!" : row.statusText ? (row.statusText==="Complete" ? "✓" : "◷") : "ⓘ"; hint: row.statusText || "Inspect shortcut"; flatStyle: true; Layout.preferredWidth: 30; onClicked: { panel.adapter.editing.select(row.key); panel.adapter.editing.inspectionView.activate(true); } }
                UiMenu {
                    id: options
                    UiMenuItem { text: "Edit shortcut"; onTriggered: panel.adapter.editing.select(row.key) }
                    UiMenuItem { text: "Inspect shortcut"; onTriggered: { panel.adapter.editing.select(row.key); panel.adapter.editing.inspectionView.activate(true); } }
                    UiMenuItem { text: "Move up"; onTriggered: panel.adapter.move(row.key,-1) }
                    UiMenuItem { text: "Move down"; onTriggered: panel.adapter.move(row.key,1) }
                    UiMenuItem { text: "Hide from shortcuts"; onTriggered: panel.adapter.hide(row.key) }
                }
            }
            Label { visible: panel.allObjects; text: row.ownerLabel + (uniformValue.unitLabel ? " · "+uniformValue.unitLabel : ""); color: Theme.muted; font.pixelSize: 10; wrapMode: Text.Wrap; Layout.fillWidth: true }
            UiButton {
                visible: row.kind === "PROPERTY" && row.reason.startsWith("Driven by")
                text: App.shortcutPanel.propertyState(row.reference, App.shortcutPanel.propertyQueries.versions[row.reference.target] || 0).reason || row.reason
                flatStyle: true; alignLeft: true; Layout.fillWidth: true
                onClicked: App.shortcutPanel.openDriver(row.reference)
            }
            Label {
                visible: !!row.geometryText
                text: row.geometryText; Layout.fillWidth: true; wrapMode: Text.WordWrap; color: Theme.muted
                font.pixelSize: 11
            }
            ShortcutValues {
                shortcutKey: row.key
                values: row.values; reference: row.reference; numericType: row.numericType
                dimension: row.dimension; writable: row.writable
                onEdited: (component,value) => panel.adapter.editValue(row.key,component,value,false)
            }
            UiQuantityField {
                id: uniformValue
                visible: row.values.length>1; canonicalValue: row.values.length ? row.values[0] : 0
                numericType: row.numericType; dimension: row.dimension
                propertyReference: row.reference
                enabled: row.writable; Layout.fillWidth: true
                ToolTip.text: "Uniform: set all components to the same value"
                onCanonicalEdited: value => panel.adapter.editValue(row.key,-1,value,true)
            }
            Rectangle {
                parent: row; width: row.width; height: 2; color: Theme.accent; z: 2
                y: list.dropAfter ? row.height : -3
                visible: list.dropKey===row.key
            }
        }
        ColumnLayout {
            anchors.centerIn: parent; width: parent.width - 16; visible: list.count === 0
            Label {
                Layout.fillWidth: true; wrapMode: Text.Wrap; horizontalAlignment: Text.AlignHCenter; color: Theme.muted
                text: search.text ? "No matching model controls." : panel.allObjects ? "Add a property to control it from here." : "No model controls for this selection."
            }
            UiButton {
                text: "Show project controls"; Layout.alignment: Qt.AlignHCenter
                visible: !panel.allObjects && !search.text
                onClicked: panel.allObjects = true
            }
        }
    }
    ShortcutEditor { visible: panel.editing; adapter: panel.adapter.editing; Layout.fillWidth: true; Layout.fillHeight: true }
}
