import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import "BrowserTree.js" as Tree

ColumnLayout {
    id: browser
    required property var keyboard
    required property string stage
    objectName: "objectBrowser"
    signal importRequested()
    signal deleteRequested(string entity)
    property bool allAnatomy: false
    property var queries: ({})
    property var expanded: ({})
    property string branch: ""
    readonly property string selected: App.selection.selectedId
    readonly property var anatomy: App.selection.treeRows.filter(r => allAnatomy || stage === "Skin" || !!r.is_tissue === (stage === "VCP"))
    readonly property var roots: Tree.tree(anatomy, App.selection.sceneChoices.browserObjects || [])
    readonly property var rows: Tree.flatten(roots, expanded, search.text.trim().toLowerCase(), 0, [])
    spacing: Theme.compactGap
    onSelectedChanged: Qt.callLater(revealSelection)
    onStageChanged: { allAnatomy = false; branch = "" }
    function revealSelection() {
        if (!selected) return
        const visible = rows.find(r => r.node.id === selected && r.node.key === branch)
        if (visible) return
        const row = Tree.find(roots, selected)
        if (!row && !allAnatomy && App.selection.objectRecord(selected).id) { allAnatomy = true; Qt.callLater(revealSelection); return }
        if (!row) return
        if (search.text && !rows.some(r => r.node.id === selected)) setQuery("")
        expanded = Tree.reveal(roots, row, expanded)
        branch = row.key
        Qt.callLater(positionSelection)
    }
    function positionSelection() {
        const index = rows.findIndex(r => r.node.key === branch)
        if (index >= 0) { hierarchy.currentIndex = index; hierarchy.positionViewAtIndex(index, ListView.Contain) }
    }
    function setQuery(value) { const copy = Object.assign({}, queries); copy[stage] = value; queries = copy }
    function toggle(row, open) { const copy = Object.assign({}, expanded); copy[row.key] = open; expanded = copy }
    function activate(entry, modifiers) {
        branch = entry.node.key
        if (!entry.node.id) toggle(entry.node, !entry.open)
        else {
            if (search.text.trim()) expanded = Tree.reveal(roots, entry.node, expanded)
            App.selection.select(entry.node.id, keyboard.matches("extendSelection", modifiers))
        }
    }
    function showOptions(row, anchor) {
        if (!row.id) return
        actions.item = row
        actions.passes = row.role === "owner" && !row.readonly ? App.skinPanel.passOptions(row.id) : ({choices:[]})
        actions.batch = row.role === "owner" && !row.readonly ? App.skinPanel.batchOptions(row.id) : ({})
        actions.popup(anchor, 0, anchor.height)
    }
    function changeFlag(field, key) {
        const old = App.runtime.state[field], args = {}
        args[field] = old.includes(key) ? old.filter(id => id !== key) : old.concat([key])
        App.runtime.run("workspace.update", args)
    }
    RowLayout {
        Layout.fillWidth: true
        Label { text: browser.stage === "Skin" || browser.allAnatomy ? "Object tree" : browser.stage === "VCP" ? "Tissue tree" : "Skeleton tree"; color: Theme.text; font.weight: Font.DemiBold; Layout.fillWidth: true }
        ToolIcon { visible: browser.stage !== "VCP" || browser.allAnatomy; glyph: "import"; text: "Import graph SCP"; enabled: !App.runtime.state.waiting; onClicked: browser.importRequested() }
        ToolIcon {
            glyph: "more"; text: "Hierarchy options"; onClicked: options.open()
            UiMenu {
                id: options
                UiMenuItem { text: "Show all anatomy"; checkable: true; checked: browser.allAnatomy || browser.stage === "Skin"; enabled: browser.stage !== "Skin"; onTriggered: browser.allAnatomy = checked }
                UiMenuItem { text: "Add group"; visible: browser.stage !== "VCP"; enabled: !App.runtime.state.waiting; onTriggered: App.runtime.run("scp.empty",{name:"Group",parent:App.selection.selectedId}) }
                UiMenuItem { text: "Group root"; visible: browser.stage !== "VCP"; enabled: !App.runtime.state.waiting; onTriggered: App.runtime.run("scp.wrap_root",{name:"Assembly"}) }
            }
        }
    }
    UiField {
        Layout.bottomMargin: Theme.compactGap
        id: search; objectName: "outlinerSearch"; Layout.fillWidth: true
        placeholderText: "Find an object…"; Accessible.name: "Search hierarchy"
        text: browser.queries[browser.stage] || ""; onTextEdited: browser.setQuery(text); onAccepted: hierarchy.forceActiveFocus()
    }
    SurfacePreview {}
    ListView {
        id: hierarchy; objectName: "hierarchy"; Layout.fillWidth: true; Layout.fillHeight: true
        clip: true; model: browser.rows; spacing: 2; keyNavigationEnabled: true
        readonly property var entry: browser.rows[currentIndex]
        Keys.onRightPressed: if (entry) browser.toggle(entry.node, true)
        Keys.onLeftPressed: if (entry) { if (entry.open) browser.toggle(entry.node, false); else if (entry.node.parentKey) currentIndex = browser.rows.findIndex(r => r.node.key === entry.node.parentKey) }
        Keys.onPressed: event => {
            if (entry && (event.key === Qt.Key_Menu || (event.key === Qt.Key_F10 && event.modifiers & Qt.ShiftModifier))) {
                browser.showOptions(entry.node, currentItem)
                event.accepted = true
            }
        }
        Keys.onReturnPressed: event => { if (entry) browser.activate(entry, event.modifiers) }
        Keys.onSpacePressed: event => { if (entry) browser.activate(entry, event.modifiers) }
        ScrollBar.vertical: ScrollBar {}
        delegate: BrowserTreeRow {
            required property int index
            required property var modelData
            entry: modelData; width: hierarchy.width
            selected: !!entry.node.id && App.selection.selectedObjects.includes(entry.node.id)
            focused: hierarchy.activeFocus && hierarchy.currentIndex === index
            onToggleRequested: browser.toggle(entry.node, !entry.open)
            onActivated: modifiers => { hierarchy.currentIndex = index; hierarchy.forceActiveFocus(); browser.activate(entry, modifiers) }
            onOptionsRequested: anchor => browser.showOptions(entry.node, anchor)
        }
        Label { anchors.centerIn: parent; width: parent.width; horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap; visible: !hierarchy.count; text: search.text ? "No matching objects" : "No objects in this stage"; color: Theme.muted }
    }
    CombinedPassDialog { id: choosePass }
    GuideBatchDialog { id: chooseBatch }
    UiMenu {
        id: actions; property var item: ({})
        property var passes: ({choices:[]})
        UiMenuItem {
            objectName: "removeFromGuideBatch"; visible: !!actions.batch.current
            text: actions.batch.unit ? "Release pass from batch…" : "Remove from batch…"
            enabled: !App.runtime.state.waiting
            onTriggered: chooseBatch.choose(actions.item.id, "WHOLE")
        }
        property var batch: ({})
        UiMenuItem {
            objectName: "addToGuideBatch"; visible: !!actions.batch.expected
            text: actions.batch.current ? "Move to batch…" : "Add to batch…"
            enabled: !App.runtime.state.waiting
            onTriggered: chooseBatch.choose(actions.item.id)
        }
        readonly property var assigned: passes.choices.find(p => p.id === passes.current)
        UiMenuItem {
            objectName: "addToCombinedPass"
            visible: actions.passes.choices.length > (actions.assigned ? 1 : 0)
            text: actions.assigned ? "Move to combined Qhull pass…" : "Add to combined Qhull pass"
            enabled: visible && !actions.passes.reason && !App.runtime.state.waiting
            detail: actions.passes.reason || ""
            onTriggered: choosePass.choose(actions.item.id, actions.passes)
        }
        UiMenuItem {
            objectName: "removeFromCombinedPass"
            visible: !!actions.assigned
            text: "Remove from pass"
            detail: actions.assigned?.label || ""
            enabled: visible && !App.runtime.state.waiting
            onTriggered: App.runtime.run("guide.pass.remove", {member: actions.item.id, pass_id: actions.passes.current})
        }
        readonly property bool imported: item.kind === "IMPORTED_MESH"
        UiMenuItem {
            visible: actions.imported
            readonly property bool shown: !!App.selection.objectRecord(actions.item.id || "").visible
            text: shown ? "Hide mesh" : "Show mesh"
            onTriggered: App.runtime.run("mesh_fit.edit", {mesh:actions.item.id, action:"visible", value:!shown})
        }
        UiMenuItem { visible: !actions.imported; text: App.runtime.state.hidden.includes(actions.item.id) ? "Show object" : "Hide object"; onTriggered: browser.changeFlag("hidden", actions.item.id) }
        UiMenuItem { visible: !actions.imported; text: App.runtime.state.unpickable.includes(actions.item.id) ? "Enable viewport picking" : "Disable viewport picking"; onTriggered: browser.changeFlag("unpickable", actions.item.id) }
        UiMenuItem { text: "Delete object…"; enabled: !actions.item.readonly && !App.runtime.state.waiting; onTriggered: browser.deleteRequested(actions.item.id) }
    }
}
