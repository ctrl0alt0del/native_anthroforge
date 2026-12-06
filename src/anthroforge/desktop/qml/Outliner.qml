import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: outliner
    signal importRequested()
    signal deleteRequested(string entity)
    property var collapsed: []
    required property bool tissueStage
    property bool allAnatomy: false
    property string skeletonQuery: ""
    property string tissueQuery: ""
    onTissueStageChanged: allAnatomy = false
    readonly property var rows: allAnatomy ? App.selection.treeRows : App.selection.treeRows.filter(row => !!row.is_tissue === tissueStage)
    readonly property var depths: hierarchyDepths()
    readonly property var filtered: rows.filter(row => accepts(row))
    spacing: 8
    function accepts(row) {
        if (search.text) return row.name.toLowerCase().indexOf(search.text.toLowerCase()) >= 0;
        let parentId = row.parent;
        while (parentId) {
            const parent = rows.find(item => item.id === parentId);
            if (parent && collapsed.includes(parentId)) return false;
            parentId = parent ? parent.parent : "";
        }
        return true;
    }
    function hierarchyDepths() {
        const levels = {}
        for (const row of rows) levels[row.id] = (levels[row.parent] ?? -1) + 1
        return levels
    }
    function toggle(values, value) {
        const copy = values.slice(), index = copy.indexOf(value);
        if (index >= 0) copy.splice(index, 1); else copy.push(value);
        return copy;
    }
    RowLayout {
        Layout.fillWidth: true; Layout.topMargin: 3
        UiField {
            id: search; objectName: "outlinerSearch"; Layout.fillWidth: true
            placeholderText: outliner.allAnatomy ? "Search anatomy" : outliner.tissueStage ? "Search tissues" : "Search skeleton"; Accessible.name: "Search hierarchy"
            text: outliner.tissueStage ? outliner.tissueQuery : outliner.skeletonQuery
            onTextEdited: if (outliner.tissueStage) outliner.tissueQuery = text; else outliner.skeletonQuery = text
            onAccepted: hierarchy.forceActiveFocus()
        }
        Label { text: outliner.rows.length; Accessible.name: text + " objects"; color: Theme.muted; font.pixelSize: 11 }
        UiButton {
            glyph: "more"; flatStyle: true; hint: "Hierarchy options"; Accessible.name: "Hierarchy options"
            onClicked: groups.open()
            UiMenu {
                id: groups
                UiMenuItem { text: "Show all anatomy"; checkable: true; checked: outliner.allAnatomy; onTriggered: outliner.allAnatomy = checked }
                UiMenuItem { text: "Add group"; visible: !outliner.tissueStage; enabled: !App.runtime.state.waiting; onTriggered: App.runtime.run("scp.empty", {name:"Group",parent:App.selection.selectedId}) }
                UiMenuItem { text: "Group root"; visible: !outliner.tissueStage; hint: "Wrap the current root in a new assembly group"; enabled: !App.runtime.state.waiting; onTriggered: App.runtime.run("scp.wrap_root",{name:"Assembly"}) }
            }
        }
    }
    ListView {
        id: hierarchy
        objectName: "hierarchy"
        Layout.fillWidth: true; Layout.fillHeight: true
        model: outliner.filtered; clip: true
        ScrollBar.vertical: ScrollBar {}
        delegate: Rectangle {
            id: row
            required property var modelData
            readonly property bool actionsVisible: rowHover.hovered || modelData.id===App.selection.selectedId
            width: hierarchy.width; height: 31; radius: Theme.radius
            HoverHandler { id:rowHover }
            color: modelData.id === App.selection.selectedId ? Theme.selection : rowHover.hovered ? Theme.hover : "transparent"
            border.color: modelData.id === App.selection.selectedId ? Theme.selectionBorder : "transparent"
            MouseArea { id: rowMouse; anchors.fill: parent; hoverEnabled: true; onClicked: { hierarchy.forceActiveFocus(); App.selection.select(row.modelData.id); } }
            RowLayout {
                anchors.fill: parent; spacing: 3; anchors.leftMargin: 3 + outliner.depths[row.modelData.id]*14; anchors.rightMargin: 4
                UiButton {
                    objectName: "expand_" + row.modelData.id
                    implicitWidth: 18; implicitHeight: 22; flatStyle: true
                    text: outliner.collapsed.indexOf(row.modelData.id) >= 0 ? "▸" : "▾"
                    opacity: outliner.rows.some(item => item.parent === row.modelData.id) ? 1 : 0
                    enabled: opacity > 0; hint: "Expand or collapse children"
                    onClicked: outliner.collapsed = outliner.toggle(outliner.collapsed,row.modelData.id)
                }
                Image { source: row.modelData.asset ? "icons/mesh.svg" : "icons/folder.svg"; sourceSize: Qt.size(14,14); opacity: row.modelData.readonly ? .4 : .85 }
                Label { text: row.modelData.name; Layout.fillWidth: true; elide: Text.ElideRight; color: row.modelData.id === App.selection.selectedId ? Theme.accent : row.modelData.readonly ? Theme.muted : Theme.text; font.pixelSize: 12; HoverHandler { id:nameHover } ToolTip.visible:nameHover.hovered && truncated; ToolTip.text:text; ToolTip.delay:500 }
                UiButton { visible:row.actionsVisible; glyph: "eye"; flatStyle: true; implicitWidth: 23; implicitHeight: 24; opacity: row.modelData.visible ? .85 : .3; hint: row.modelData.visible ? "Hide object" : "Show object"; onClicked: App.runtime.run("workspace.update",{hidden:outliner.toggle(App.runtime.state.hidden,row.modelData.id)}) }
                UiButton { visible:row.actionsVisible; glyph: "delete"; objectName: "delete_" + row.modelData.id; flatStyle: true; implicitWidth: 23; implicitHeight: 24; enabled: !row.modelData.readonly && !App.runtime.state.waiting; hint: "Delete, preserving children"; onClicked: outliner.deleteRequested(row.modelData.id) }
                UiButton { visible:row.actionsVisible; glyph: "target"; flatStyle: true; implicitWidth: 23; implicitHeight: 24; opacity: row.modelData.pickable ? .85 : .3; hint: "Toggle viewport picking"; onClicked: App.runtime.run("workspace.update",{unpickable:outliner.toggle(App.runtime.state.unpickable,row.modelData.id)}) }
            }
        }
        Label { anchors.centerIn: parent; width: parent.width-12; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; visible: !outliner.filtered.length; text: search.text ? "No matching objects" : outliner.tissueStage ? "Create tissue on a guide surface." : "Create a primitive to start the skeleton."; color: Theme.muted; lineHeight: 1.5 }
    }
    RowLayout {
        Layout.fillWidth: true
        visible: !outliner.tissueStage || outliner.allAnatomy
        UiButton { text: "Import"; glyph: "import"; Layout.fillWidth: true; enabled: !App.runtime.state.waiting; onClicked: outliner.importRequested() }
    }
}
