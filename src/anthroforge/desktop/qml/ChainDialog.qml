import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiDialog {
    id: dialog
    objectName: "chainDialog"
    parent: Overlay.overlay
    anchors.centerIn: parent
    modal: true
    focus: true
    title: "Fill Region  ·  Connect chains"
    width: Math.min(840, parent.width - 2 * Theme.inset)
    height: Math.min(655, parent.height - 2 * Theme.inset)
    property string member: ""
    property string token: ""
    property var options: ({})
    property var rows: []
    property int pick: -1
    property string issue: ""
    readonly property var bones: {
        const result = {}
        for (const b of options.bones || []) result[b.key] = b
        return result
    }
    readonly property var selected: rows[pick] || null
    readonly property int links: rows.filter(r => r.connect).length
    readonly property bool valid: links > 0 && rows.every(r => r.axis.length > 1)
    readonly property bool loading: !!token
    function choose(key) {
        member = key
        detect("")
        open()
    }
    function detect(root) {
        issue = ""
        rows = []
        options = {}
        pick = -1
        token = App.skinPanel.chains.detect(member,root)
    }
    Connections {
        target: App.skinPanel.chains
        function onReady(serial, data, error) {
            if (serial !== dialog.token) return
            dialog.token = ""
            dialog.issue = error
            if (error) return
            dialog.options = data
            name.text = data.label
            dialog.populate(data.saved.length ? data.saved : data.detected)
        }
    }
    function path(row) {
        const axis = App.skinPanel.chains.axis(options,row.members)
        return {members:row.members, axis:axis, depth:row.depth ?? null, connect:row.connect}
    }
    function populate(list) {
        issue = ""
        rows = list.map(row => path(row))
        pick = rows.length ? 0 : -1
    }
    function modify(i,patch) {
        issue = ""
        const copy = rows.slice()
        copy[i] = Object.assign({},rows[i],patch)
        rows = copy
    }
    function depth(t) {
        if (selected) modify(pick,{depth:t})
    }
    function reorder(delta) {
        const copy = rows.slice()
        copy.splice(pick+delta,0,copy.splice(pick,1)[0])
        rows = copy.map((r,i) => Object.assign({},r,{connect:rows[i].connect}))
        pick += delta
        issue = ""
    }
    function remove() {
        const copy = rows.slice()
        copy.splice(pick,1)
        if (pick > 0) copy[pick-1] = Object.assign({},copy[pick-1],{connect:false})
        rows = copy
        pick = Math.min(pick,rows.length-1)
        issue = ""
    }
    function insert(index, candidate) {
        const copy = rows.slice()
        const next = index < copy.length
        if (index > 0) copy[index-1] = Object.assign({},copy[index-1],{connect:true})
        copy.splice(index,0,path(Object.assign({},candidate,{connect:next})))
        rows = copy
        pick = index
        issue = ""
    }
    function add() {
        const used = key => rows.some(r => r.members.includes(key))
        const found = options.detected.findIndex(c => !c.members.some(used))
        if (found >= 0) {
            const after = options.detected.slice(found+1).map(c => c.members[0])
            const pos = rows.findIndex(r => after.includes(r.members[0]))
            insert(pos < 0 ? rows.length : pos,options.detected[found])
            return
        }
        const next = options.bones.find(b => !used(b.key))
        if (next) insert(rows.length,{members:[next.key],depth:.5})
    }
    function changePath(keys) {
        const t = keys.length === 1 ? selected.depth ?? .5 : selected.depth
        modify(pick,path({members:keys,depth:t,connect:selected.connect}))
    }
    function ancestors(key) {
        const result = []
        while (bones[key]) {
            result.unshift(key)
            key = bones[key].parent
        }
        return result
    }
    function changeTip(key) {
        const parents = ancestors(key)
        const index = parents.indexOf(selected.members[0])
        changePath(index >= 0 ? parents.slice(index) : [key])
    }
    function submit() {
        const chains = rows.map(r => ({members:r.members,depth:r.depth,connect:r.connect}))
        const args = {member:member,root:options.root,revision:options.revision,
                      batch_id:options.batch_id,label:name.text,chains:chains}
        const id = App.runtime.run("guide.chains.configure",args)
        if (id) accept()
        else issue = App.runtime.state.message
    }
    function clearFill() {
        const args = {batch_id:options.batch_id, revision:options.revision}
        if (App.runtime.run("guide.chains.clear",args)) accept()
        else issue = App.runtime.state.message
    }
    contentItem: ColumnLayout {
        spacing: Theme.gap
        RowLayout {
            visible: !dialog.loading && !!dialog.options.root
            Label { text: "Region"; color: Theme.muted }
            GuideCombo {
                objectName: "chainRegion"
                readonly property var roots: dialog.options.roots || []
                model: roots.map(r => r.name)
                currentIndex: roots.findIndex(r => r.key === dialog.options.root)
                onActivated: index => dialog.detect(roots[index].key)
                Layout.preferredWidth: 1
            }
            Label { text: "Group"; color: Theme.muted }
            UiField {
                id: name
                objectName: "chainGroup"
                Accessible.name: "Group name"
                placeholderText: "Group name"
                Layout.fillWidth: true
                Layout.preferredWidth: 1
            }
        }
        Item {
            visible: dialog.loading || !dialog.options.root
            Layout.fillWidth: true
            Layout.fillHeight: true
            Column {
                visible: dialog.loading
                anchors.centerIn: parent
                BusyIndicator { running: dialog.loading; anchors.horizontalCenter: parent.horizontalCenter }
                Label { text: "Finding chains and joint positions…"; color: Theme.muted }
            }
        }
        RowLayout {
            visible: !dialog.loading && !!dialog.options.root
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: Theme.inset
            ChainControls {
                editor: dialog
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 350
                Layout.minimumWidth: 255
            }
            ColumnLayout {
                visible: dialog.width > 580
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.preferredWidth: 370
                ChainSketch {
                    editor: dialog
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                }
                Label {
                    text: "Drag a handle to set the fill extent"
                    color: Theme.muted
                    Layout.alignment: Qt.AlignHCenter
                }
            }
        }
        Label {
            Layout.fillWidth: true
            visible: !!text
            color: Theme.accent
            textFormat: Text.PlainText
            wrapMode: Text.Wrap
            text: dialog.issue || (!dialog.options.root ? "" :
                  !dialog.valid ? "Choose at least two valid paths and enable a gap." :
                  dialog.options.fill ? "Replaces the inherited fill at " + dialog.options.fill + " with this group." : "")
        }
        RowLayout {
            Label {
                visible: !!dialog.options.root
                text: dialog.rows.length + " chains · " + dialog.links + " gaps to fill\nRebuild layer 0 to update the guide."
                color: Theme.muted
                wrapMode: Text.Wrap
                Layout.fillWidth: true
            }
            Item { Layout.fillWidth: !dialog.options.root }
            UiButton {
                objectName: "clearChains"
                text: "Clear fill"
                hint: "Remove all connections and keep this guide batch"
                visible: !!dialog.options.saved?.length
                enabled: !App.runtime.state.waiting
                onClicked: dialog.clearFill()
            }
            UiButton { text: "Cancel"; onClicked: dialog.reject() }
            UiButton {
                objectName: "applyChains"
                text: "Apply"
                primary: true
                enabled: !dialog.loading && dialog.valid && !!name.text.trim() && !App.runtime.state.waiting
                onClicked: dialog.submit()
            }
        }
    }
}
