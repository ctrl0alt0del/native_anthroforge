import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property var batch
    readonly property string batchId: batch?.id || ""
    readonly property var passes: batch?.passes || []
    readonly property var current: passChoice.selectedRow
    readonly property var members: batch?.members || []
    readonly property var member: memberChoice.selectedRow
    readonly property var owner: passes.find(p => p.members.includes(member?.id))
    readonly property bool enrolled: !!current && owner?.id === current.id
    Layout.fillWidth: true
    spacing: Theme.gap
    onBatchIdChanged: if (newPass.visible) newPass.reject()

    function operate(action, options) {
        return App.runtime.run("guide.batch.pass." + action, Object.assign({batch_id:batchId}, options))
    }
    function editPass(fields) {
        const options = Object.assign({pass_id:current.id}, fields)
        if (destination.currentIndex > 0)
            options.group = destination.currentIndex === 1 ? "" : destination.currentText
        operate("configure", options)
    }
    function toggleMember() {
        const keys = current.members
        editPass({members:enrolled ? keys.filter(k => k !== member.id) : keys.concat([member.id])})
    }
    Label {
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        color: Theme.muted
        text: panel.current ? "Combined Qhull pass" : "Combine SCPs into a single hull."
    }
    UiButton {
        visible: !panel.current
        objectName: "createFirstBatchPass"
        Layout.fillWidth: true
        text: "New pass"
        glyph: "plus"
        onClicked: newPass.begin("")
    }
    RowLayout {
        Layout.fillWidth: true
        visible: !!panel.current
        spacing: Theme.compactGap
        GuideChoice {
            id: passChoice
            objectName: "batchPassSelector"
            rows: panel.passes
            Accessible.name: "Combined Qhull pass · " + currentText
        }
        ToolIcon {
            id: actions
            objectName: "batchPassActions"
            glyph: "more"
            text: "Pass actions"
            implicitWidth: Theme.controlHeight
            ToolTip.visible: !menu.visible && (hovered || visualFocus)
            onClicked: menu.popup(actions, 0, height)
            UiMenu {
                id: menu
                UiMenuItem {
                    objectName: "newBatchPass"
                    text: "New pass…"
                    onTriggered: newPass.begin("")
                }
                UiMenuItem {
                    objectName: "deleteBatchPass"
                    text: "Dissolve pass"
                    detail: "Keep its SCPs in the batch"
                    onTriggered: panel.operate("delete", {pass_id:panel.current.id})
                }
            }
        }
    }
    BatchNameDialog {
        id: newPass
        title: "New Qhull pass"
        verb: "Create"
        fieldName: "batchPassName"
        acceptName: "createBatchPass"
        submit: name => {
            const key = panel.operate("create", {label:name})
            if (key) passChoice.selectedId = key
            return !!key
        }
        onClosed: if (panel.current) passChoice.forceActiveFocus()
    }
    ColumnLayout {
        Layout.fillWidth: true
        visible: !!panel.current
        spacing: Theme.compactGap
        UiCheck {
            objectName: "separateMirrors"
            Layout.fillWidth: true
            text: "Split by mirror rule"
            checked: !!panel.current?.separate
            onClicked: panel.editPass({separate:checked})
        }
        Label {
            visible: destination.visible
            text: "Group after merge"
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            color: Theme.muted
        }
        GuideCombo {
            id: destination
            objectName: "mergedHullGroup"
            visible: !!panel.batch?.groups.length
            model: ["Keep groups if equal","Automatic"].concat(panel.batch?.groups || [])
            Accessible.name: "Group after merge · " + currentText
        }
        Label {
            text: "SCP"
            color: Theme.muted
            visible: !!panel.member
            Layout.topMargin: Theme.gap
        }
        GuideChoice {
            id: memberChoice
            objectName: "batchMember"
            rows: panel.members
            textRole: "name"
            Accessible.name: "SCP · " + currentText
        }
        UiButton {
            visible: !!panel.member && (!panel.owner || panel.enrolled)
            text: panel.enrolled ? "Remove from pass" : "Add to pass"
            Layout.fillWidth: true
            objectName: "changePassMember"
            onClicked: panel.toggleMember()
        }
        Label {
            visible: !panel.member || (!!panel.owner && !panel.enrolled)
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            color: Theme.muted
            text: !panel.member ? "Add SCPs to the batch from the tree."
                : "Already in " + (panel.owner?.label || "") + ". Remove it there first."
        }
        UiSection {
            readonly property int count: panel.current?.members.length ?? 0
            title: count + (count === 1 ? " member" : " members")
            expanded: false
            visible: count > 0
            Layout.topMargin: Theme.gap
            Repeater {
                model: panel.members.filter(m => panel.current?.members.includes(m.id))
                Label {
                    required property var modelData
                    text: modelData.name
                    Layout.fillWidth: true
                    wrapMode: Text.Wrap
                    color: Theme.text
                }
            }
        }
    }
}
