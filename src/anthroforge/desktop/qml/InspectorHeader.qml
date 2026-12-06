import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: header
    objectName: "inspectorHeader"
    readonly property var selected: App.selection.selectedData
    readonly property bool writable: !!selected.id && !selected.readonly && !App.runtime.state.waiting
    readonly property bool scp: !selected.is_control && !selected.is_construction && !selected.is_tissue
    readonly property string category: selected.is_tissue ? "TISSUE" : selected.kind || "SCP"
    readonly property var guide: App.authoring.state.standalone ? App.authoring.state.curves?.[0] : null
    function subtitle() {
        const kind = DisplayNames.label(selected.primitive?.kind || category)
        const geometry = guide ? DisplayNames.label(guide.engine) + " " + kind.toLowerCase() + " · " + (guide.points?.length || 0) + " points" : kind
        return geometry + (selected.readonly ? " · Read-only" : "")
    }
    property bool compactOverview: false
    property bool overviewExpanded: false
    signal toggleOverview()
    signal inspectRequested()
    signal deleteRequested(string entity)
    signal imageRequested(string entity)
    function focusInspect() { details.forceActiveFocus() }
    function rename(target, name) {
        const row = App.selection.objectRecord(target)
        if (row.is_control) App.runtime.run("control.update", {control:target, name:name})
        else App.selection.rename(target, name, row.is_construction || row.is_tissue ? "object" : "scp")
    }
    Layout.fillWidth: true; Layout.margins: Theme.inset; spacing: 3
    RowLayout {
        Layout.fillWidth: true
        ToolIcon {
            visible: header.compactOverview; objectName: "toggleOverview"
            text: header.overviewExpanded ? "Collapse overview details" : "Expand overview details"
            checked: header.overviewExpanded; glyph: checked ? "chevron-down" : "chevron-right"
            implicitWidth: 26; implicitHeight: 28; onClicked: header.toggleOverview()
        }
        Label { text: "Overview"; Layout.fillWidth: true; font.weight: Font.DemiBold; color: Theme.muted }
        ToolIcon { id: details; objectName: "inspectPage"; text: "Inspect"; glyph: "inspect"; onClicked: header.inspectRequested() }
        UiButton {
            glyph: "more"; hint: "Actions for " + (header.selected.name || "selection"); flatStyle: true
            onClicked: actions.popup()
            UiMenu {
                id: actions
                UiMenuItem { text: "Rename"; enabled: header.writable; onTriggered: { nameEditor.forceActiveFocus(); nameEditor.selectAll() } }
                UiMenuItem { text: "Duplicate"; visible: header.scp; enabled: header.writable; onTriggered: App.runtime.run("scp.duplicate", {entity:header.selected.id}) }
                UiMenuItem { objectName: "addObjectImage"; text: "Add reference image…"; visible: header.selected.kind !== "IMAGE"; enabled: header.writable && !App.runtime.state.editing; onTriggered: header.imageRequested(header.selected.id) }
                UiMenuItem { text: "Hide instance"; visible: !!header.selected.mirror_source; onTriggered: App.runtime.run("view.hide", {targets:[header.selected.id]}) }
                UiMenuItem { text: "Isolate"; visible: !!header.selected.mirror_source; onTriggered: App.runtime.run("view.isolate", {targets:[header.selected.id]}) }
                UiMenuItem { text: "Delete " + (header.selected.name || "object"); enabled: header.writable; onTriggered: header.deleteRequested(header.selected.id) }
            }
        }
    }
    NameEdit {
        id: nameEditor; objectName: header.selected.is_tissue ? "tissueName" : "entityName"
        Layout.fillWidth: true; font.pixelSize: 17; font.weight: Font.DemiBold
        Accessible.name: "Object name"; targetId: header.selected.id || ""; modelName: header.selected.name || ""
        background: Rectangle {
            color: nameEditor.activeFocus || nameEditor.hovered ? Theme.field : "transparent"
            border.color: nameEditor.activeFocus ? Theme.focus : "transparent"; radius: Theme.radius
        }
        leftPadding: nameEditor.activeFocus ? Theme.gap : 0
        readOnly: !header.writable; onRenameRequested: (target, name) => header.rename(target, name)
    }
    RowLayout {
        Layout.fillWidth: true
        Label {
            Layout.fillWidth: true; color: Theme.muted
            text: header.subtitle(); wrapMode: Text.WordWrap
        }
        ToolIcon {
            visible: !!header.guide; text: "Frame curve"; glyph: "frame"; flatStyle: true
            hint: "Frame selected curve · F"; onClicked: App.viewport.frameSelection()
        }
        UiButton { objectName: "selectMirrorSource"; text: "Select source"; flatStyle: true; visible: !!header.selected.mirror_source; onClicked: App.selection.select(header.selected.mirror_source) }
    }
}
