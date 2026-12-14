import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiDialog {
    id: dialog
    objectName: "guideBatchDialog"
    parent: Overlay.overlay
    anchors.centerIn: parent
    modal: true
    width: Math.min(400, parent.width - 24)
    signal created(string key)
    onOpened: if (name.visible) name.forceActiveFocus()
    property string member: ""
    property var options: ({})
    property string releaseMode: ""
    readonly property bool whole: releaseMode === "WHOLE"
    property var removing: null
    readonly property bool creating: target.currentIndex === target.count - 1
    readonly property var choices: options.choices || []
    readonly property var dissolved: (removing?.passes || []).filter(p => !p.compatible)
    title: removing ? "Delete " + removing.label + "?" : releaseMode ? "Remove from batch?"
         : !member ? "New batch" : options.current ? "Move to batch" : "Add to batch"
    function choose(key, mode = "", deleted = null) {
        member = key
        options = key ? App.skinPanel.batchOptions(key) : ({})
        releaseMode = mode
        removing = deleted
        issue.text = ""
        name.clear()
        target.currentIndex = 0
        open()
    }
    function assign() {
        const args = member ? {member:member, expected:options.expected} : ({})
        if (!creating) {
            App.runtime.run("guide.batch.assign", Object.assign(args, {batch_id:choices[target.currentIndex].id}))
            return true
        }
        const key = App.runtime.run("guide.batch.create", Object.assign(args, {label:name.text}))
        if (key) created(key)
        else {
            issue.text = App.runtime.state.message
            name.forceActiveFocus()
        }
        return !!key
    }
    function submit() {
        if (member && JSON.stringify(options) !== JSON.stringify(App.skinPanel.batchOptions(member))) {
            choose(member, releaseMode)
            return
        }
        if (whole) App.runtime.run("guide.batch.release", {member:member, expected:options.expected})
        else if (removing) {
            App.runtime.run("guide.batch.delete", {batch_id:removing.id, expected:removing.members.map(m => m.id)})
        } else if (releaseMode) {
            App.runtime.run("skin.contributor.configure", {owner:member, values:{build_mode:releaseMode}})
        } else if (!assign()) return
        close()
    }
    contentItem: ColumnLayout {
        spacing: Theme.gap
        Label {
            Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text
            visible: !!text
            text: dialog.removing ? "Return these SCPs to Follow Geometry."
                : dialog.whole ? "Return these SCPs to Follow Geometry."
                    + (dialog.options.unit ? (dialog.options.dissolve ? " Dissolve " : " Keep ") + dialog.options.unit + "." : "")
                : dialog.releaseMode ? "Remove only " + dialog.options.label + " from its batch"
                  + (dialog.options.unit ? " and " + dialog.options.unit : "") + "?"
                : dialog.options.unit ? "The entire pass moves together · " + dialog.options.unit : ""
        }
        UiScrollView {
            visible: dialog.whole || (!dialog.releaseMode && (!!dialog.member || !!dialog.removing))
            Layout.fillWidth: true; Layout.preferredHeight: Math.min(138, names.implicitHeight + 4)
            contentWidth: availableWidth
            Label {
                id: names
                width: parent.width; wrapMode: Text.Wrap; color: Theme.muted
                text: (dialog.removing?.members.map(m => m.name) || dialog.options.names || []).join(", ")
            }
        }
        Label {
            visible: dialog.dissolved.length > 0; Layout.fillWidth: true; wrapMode: Text.Wrap
            text: "These passes cannot stand alone and will dissolve · " + dialog.dissolved.map(p => p.label).join(", ")
            color: Theme.text
        }
        UiCombo {
            id: target; objectName: "guideBatchTarget"; Layout.fillWidth: true
            visible: !dialog.releaseMode && !dialog.removing && dialog.choices.length > 0
            model: dialog.choices.map(b => b.label).concat(["New batch…"])
        }
        UiField {
            id: name; objectName: "newBatchName"; Layout.fillWidth: true
            visible: !dialog.releaseMode && !dialog.removing && dialog.creating
            placeholderText: "Batch name"
            onTextEdited: issue.text = ""
            onAccepted: if (apply.enabled) dialog.submit()
        }
        Label {
            id: issue
            visible: name.visible && !!text
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            color: Theme.accent
        }
        RowLayout {
            Layout.alignment: Qt.AlignRight
            UiButton { text: "Cancel"; onClicked: dialog.reject() }
            UiButton {
                id: apply; objectName: "applyBatchChoice"
                enabled: !App.runtime.state.waiting && (!!dialog.removing || !!dialog.releaseMode
                         || (dialog.creating ? !!name.text.trim() : target.currentIndex >= 0))
                text: dialog.removing ? "Delete batch" : dialog.releaseMode ? "Remove"
                    : dialog.options.current ? "Move" : dialog.creating ? "Create" : "Add"
                primary: true; onClicked: dialog.submit()
            }
        }
    }
}
