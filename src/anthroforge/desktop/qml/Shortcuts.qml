import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    signal inspectRequested()
    property var adapter: App.shortcutPanel
    readonly property bool writableScope: allObjects || !App.selection.selectedData.mirror_source
    property bool allObjects: false
    property bool affecting: false
    function chooseScope(scope) {
        affecting = scope === "affected"
        allObjects = scope === "project"
        refresh()
    }
    property bool choosing: false
    property bool editing: !!adapter.editing.details.id
    spacing: Theme.inset
    function refresh() { adapter.configureScope(visible, allObjects, search.text, affecting); }
    onVisibleChanged: refresh()
    onAllObjectsChanged: refresh()
    Component.onCompleted: refresh()
    RowLayout {
        visible: !panel.editing && !panel.choosing; Layout.fillWidth: true; spacing: Theme.compactGap
        UiCombo {
            Layout.fillWidth: true; Layout.minimumWidth: 0; Accessible.name: "Model control scope"
            model: ["Owned by selection", "Affecting selection", "Whole project"]
            currentIndex: panel.allObjects ? 2 : panel.affecting ? 1 : 0
            onActivated: index => panel.chooseScope(["owned", "affected", "project"][index])
        }
        ToolIcon {
            objectName: "addModelProperty"; glyph: "plus"; text: "Add property…"; enabled: panel.writableScope
            onClicked: { panel.choosing = true; propertySearch.clear(); panel.adapter.discover("") }
        }
        ToolIcon {
            objectName: "newModelDriver"; glyph: "chain"; text: "New driver"; enabled: panel.writableScope
            onClicked: { panel.chooseScope("project"); panel.adapter.createDriver() }
        }
    }
    UiField { id: search; visible: !panel.choosing && !panel.editing; Layout.fillWidth: true; placeholderText: "Search model controls"; onTextChanged: panel.refresh() }
    ColumnLayout {
        enabled: panel.writableScope; visible: panel.choosing && !panel.editing; Layout.fillHeight: true; Layout.fillWidth: true; spacing: 4
        RowLayout {
            ToolIcon { glyph: "undo"; text: "Back to model controls"; onClicked: panel.choosing = false }
            UiField { id: propertySearch; Layout.fillWidth: true; Layout.minimumWidth: 0; placeholderText: "Find a numerical property"; onTextChanged: panel.adapter.discover(text) }
        }
        ListView {
            Layout.fillWidth: true; Layout.fillHeight: true; clip: true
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
    ListView {
        id: list; enabled: panel.writableScope; objectName: "shortcutList"; Layout.fillWidth: true; Layout.fillHeight: true
        property string dropKey: ""
        property bool dropAfter: false
        visible: !panel.editing && !panel.choosing
        clip: true; spacing: Theme.gap; model: panel.adapter.rows
        ScrollBar.vertical: ScrollBar {}
        delegate: Pane {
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
            width: ListView.view.width; padding: Theme.gap
            background: Rectangle { radius: Theme.radius; color: Theme.canvas }
            contentItem: ColumnLayout {
                spacing: Theme.compactGap
                RowLayout {
                    Layout.fillWidth: true
                    UiListReorderHandle {
                        objectName: "reorderShortcut"+row.key; view: list; key: row.key
                        onPlaced: (target,after) => panel.adapter.place(row.key,target,after)
                    }
                    UiButton {
                        objectName: "editShortcut_" + row.key; Layout.fillWidth: true; Layout.minimumWidth: 0
                        text: row.label; hint: "Edit " + row.label; flatStyle: true; alignLeft: true
                        font.weight: Font.DemiBold; onClicked: panel.adapter.editing.select(row.key)
                    }
                    ToolIcon { implicitWidth: 26; glyph: "more"; text: "Shortcut options"; onClicked: options.open() }
                    ToolIcon { objectName: "shortcutStatus_"+row.key; implicitWidth: 26; text: "Inspect shortcut"; glyph: "inspect"; hint: row.statusText; onClicked: { panel.adapter.editing.select(row.key); panel.inspectRequested(); } }
                    UiMenu {
                        id: options
                        UiMenuItem { text: "Edit shortcut"; onTriggered: panel.adapter.editing.select(row.key) }
                        UiMenuItem { text: "Inspect shortcut"; onTriggered: { panel.adapter.editing.select(row.key); panel.inspectRequested(); } }
                        UiMenuItem { text: "Move up"; onTriggered: panel.adapter.move(row.key,-1) }
                        UiMenuItem { text: "Move down"; onTriggered: panel.adapter.move(row.key,1) }
                        UiMenuItem { text: "Hide from shortcuts"; onTriggered: panel.adapter.hide(row.key) }
                    }
                }
                Label { visible: panel.allObjects || panel.affecting; text: row.ownerLabel + (uniformValue.unitLabel ? " · "+uniformValue.unitLabel : ""); color: Theme.muted; font.pixelSize: 10; wrapMode: Text.Wrap; Layout.fillWidth: true }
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
                onClicked: panel.chooseScope("project")
            }
        }
    }
    ShortcutEditor { enabled: panel.writableScope; onInspectRequested: panel.inspectRequested(); visible: panel.editing; adapter: panel.adapter.editing; Layout.fillWidth: true; Layout.fillHeight: true }
}
