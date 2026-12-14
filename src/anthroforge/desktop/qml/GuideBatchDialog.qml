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
    focus: true
    width: Math.min(dissolved.length ? 650 : 400, parent.width - 2 * Theme.inset)
    readonly property var affected: removing?.members.map(m => m.name) || options.names || []
    readonly property bool multiple: affected.length > 1
    readonly property bool returning: !!removing || whole
    signal created(string key)
    onOpened: {
        if (name.visible) name.forceActiveFocus()
        else if (target.visible) target.forceActiveFocus()
    }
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
    component AffectedList: ColumnLayout {
        id: list
        required property var entries
        required property string heading
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        Layout.preferredWidth: 1
        Layout.alignment: Qt.AlignTop
        spacing: Theme.gap
        Label {
            Layout.fillWidth: true
            text: list.heading
            font.weight: Font.DemiBold
            color: Theme.text
            wrapMode: Text.Wrap
        }
        UiScrollView {
            id: scroll
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            Layout.preferredHeight: Math.min(names.implicitHeight, 210)
            activeFocusOnTab: contentHeight > availableHeight
            Accessible.name: list.heading
            onVisibleChanged: if (visible) contentItem.contentY = 0
            Column {
                id: names
                width: scroll.availableWidth
                spacing: Theme.gap
                Repeater {
                    model: list.entries
                    Label {
                        required property string modelData
                        width: names.width
                        textFormat: Text.PlainText
                        text: modelData
                        color: Theme.muted
                        wrapMode: Text.Wrap
                    }
                }
            }
        }
    }
    contentItem: ColumnLayout {
        spacing: Theme.inset
        Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            color: Theme.text
            visible: !!text
            textFormat: Text.PlainText
            text: dialog.removing && !dialog.affected.length ? "This batch has no SCPs."
                : dialog.whole && dialog.options.unit
                    ? dialog.options.unit + (dialog.options.dissolve ? " will dissolve." : " will stay together.")
                : dialog.releaseMode && !dialog.whole ? "Remove only " + dialog.options.label + " from its batch"
                    + (dialog.options.unit ? " and " + dialog.options.unit : "") + "?"
                : dialog.options.unit && !dialog.returning
                    ? (dialog.multiple ? "The entire pass moves together" : dialog.options.label + " moves with its pass")
                        + " · " + dialog.options.unit
                : !dialog.returning && !dialog.multiple ? dialog.affected[0] || "" : ""
        }
        RowLayout {
            visible: dialog.returning ? dialog.affected.length > 0 : !dialog.releaseMode && dialog.multiple
            Layout.fillWidth: true
            spacing: Theme.sectionGap
            AffectedList {
                entries: dialog.affected
                heading: dialog.returning
                    ? entries.length + (dialog.multiple ? " SCPs return" : " SCP returns") + " to Follow Geometry"
                    : entries.length + " SCPs"
            }
            AffectedList {
                entries: dialog.dissolved.map(p => p.label)
                visible: entries.length > 0
                heading: entries.length + (entries.length === 1 ? " pass will dissolve" : " passes will dissolve")
            }
        }
        GuideCombo {
            id: target
            objectName: "guideBatchTarget"
            Accessible.name: "Destination batch · " + currentText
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
