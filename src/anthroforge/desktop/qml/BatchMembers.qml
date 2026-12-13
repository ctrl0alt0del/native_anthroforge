import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property var batch
    property string passId: ""
    readonly property var passes: batch?.passes || []
    readonly property var current: passes.find(p => p.id === passId) || passes[0]
    readonly property var members: batch?.members || []
    readonly property var hulls: batch?.hulls || []
    readonly property var hull: hulls[hullChoice.currentIndex]
    Layout.fillWidth: true; spacing: Theme.gap
    function operate(action, options) {
        App.runtime.run("guide.batch." + action, Object.assign({batch_id:batch.id}, options))
    }
    function editPass(fields) {
        const options = Object.assign({pass_id:current.id}, fields)
        if (destination.currentIndex > 0) options.group = destination.currentIndex === 1 ? "" : destination.currentText
        operate("pass.configure", options)
    }
    Label {
        text: "Combined Qhull passes"; color: Theme.text
        font.weight: Font.DemiBold; Layout.fillWidth: true; wrapMode: Text.Wrap
    }
    RowLayout {
        Layout.fillWidth: true
        UiField {
            id: passLabel; objectName: "batchPassName"
            placeholderText: "New pass"; Layout.fillWidth: true; Layout.minimumWidth: 0
            onAccepted: if (create.enabled) create.clicked()
        }
        UiButton {
            id: create; text: "Create"; objectName: "createBatchPass"
            enabled: !!passLabel.text.trim()
            onClicked: {
                panel.operate("pass.create", {label:passLabel.text})
                panel.passId = panel.passes.find(p => p.label === passLabel.text.trim())?.id || ""
                passLabel.clear()
            }
        }
    }
    UiCombo {
        Layout.fillWidth: true; visible: panel.passes.length > 0
        objectName: "batchPassSelector"; model: panel.passes; textRole: "label"; valueRole: "id"
        currentIndex: panel.passes.findIndex(p => p.id === panel.current?.id)
        onActivated: panel.passId = currentValue
    }
    UiCheck {
        objectName: "separateMirrors"; text: "Split by mirror rule"; visible: !!panel.current
        checked: !!panel.current?.separate
        onClicked: panel.editPass({separate:checked})
    }
    UiCombo {
        id: destination; objectName: "mergedHullGroup"; Layout.fillWidth: true
        visible: !!panel.current && !!panel.batch?.groups.length
        model: ["Keep groups if equal","Automatic"].concat(panel.batch?.groups || [])
    }
    UiCombo {
        id: memberChoice; objectName: "batchMember"; Layout.fillWidth: true
        model: panel.members; textRole: "name"; valueRole: "id"
        visible: panel.members.length > 0
    }
    UiButton {
        readonly property bool enrolled: !!panel.current?.members.includes(memberChoice.currentValue)
        visible: !!panel.current && panel.members.length > 0
        enabled: enrolled || !panel.members[memberChoice.currentIndex]?.combined
        text: enrolled ? "Remove from pass" : "Add to pass"
        Layout.fillWidth: true; objectName: "changePassMember"
        onClicked: {
            const key = memberChoice.currentValue
            const keys = panel.current.members
            panel.editPass({members:enrolled ? keys.filter(k => k !== key) : keys.concat([key])})
        }
    }
    Label {
        visible: !!panel.current; Layout.fillWidth: true; wrapMode: Text.Wrap
        color: Theme.muted
        text: panel.members.filter(m => panel.current?.members.includes(m.id)).map(m => m.name).join(", ") || "Empty pass"
    }
    UiButton {
        visible: !!panel.current; Layout.fillWidth: true
        text: "Dissolve pass"; objectName: "deleteBatchPass"
        onClicked: panel.operate("pass.delete", {pass_id:panel.current.id})
    }
    Label {
        text: "Remesh separately"; visible: !!panel.hulls.length
        Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text; font.weight: Font.DemiBold
    }
    UiCombo {
        id: hullChoice; Layout.fillWidth: true; objectName: "batchHull"
        visible: !!panel.hulls.length; model: panel.hulls; textRole: "label"
    }
    Label {
        visible: !!panel.hull; Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted
        text: "Hull density " + (panel.hull?.density || 1) + "× · highest value per connected contour"
    }
    UiCombo {
        id: groupChoice; Layout.fillWidth: true; objectName: "batchHullGroup"
        visible: !!panel.hull
        model: ["Automatic"].concat(panel.batch?.groups || []).concat(["New group…"])
        currentIndex: panel.hull?.group ? model.indexOf(panel.hull.group) : 0
        onActivated: {
            if (currentIndex === count - 1) groupName.forceActiveFocus()
            else panel.group(currentIndex === 0 ? "" : currentText)
        }
    }
    UiField {
        id: groupName; visible: groupChoice.visible && groupChoice.currentIndex === groupChoice.count - 1
        Layout.fillWidth: true; placeholderText: "Group name · Enter"
        onAccepted: if (text.trim()) { panel.group(text); clear() }
    }
    function group(name) {
        operate("remesh", {hull:hull.hull, instance:hull.instance, group:name})
    }
}
