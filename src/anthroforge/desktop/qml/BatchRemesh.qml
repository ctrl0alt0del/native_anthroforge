import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property var batch
    readonly property var hulls: batch?.hulls || []
    readonly property var hull: selection.selectedRow
    readonly property string identity: hull?.id || ""
    Layout.fillWidth: true
    spacing: Theme.gap
    onIdentityChanged: if (newGroup.visible) newGroup.reject()

    function assign(row, name) {
        return App.runtime.run("guide.batch.remesh", {
            batch_id:batch.id, hull:row.hull, instance:row.instance, group:name
        })
    }
    Repeater {
        model: panel.batch?.missing || []
        delegate: UiButton {
            required property int index
            required property var modelData
            Layout.fillWidth: true
            objectName: "clearMissingHull_" + index
            text: "Clear missing hull · " + modelData.group
            onClicked: panel.assign(modelData, "")
        }
    }
    Label {
        visible: !panel.hull
        text: "Add SCPs to the batch from the tree to choose a hull."
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        color: Theme.muted
    }
    ColumnLayout {
        Layout.fillWidth: true
        visible: !!panel.hull
        spacing: Theme.compactGap
        RowLayout {
            Layout.fillWidth: true
            Label { text: "Hull"; color: Theme.muted; Layout.fillWidth: true }
            Label { text: (panel.hull?.density ?? 1) + "× density"; color: Theme.muted }
            UiHelp { explanation: "Each connected contour uses its highest hull density." }
        }
        GuideChoice {
            id: selection
            objectName: "batchHull"
            Accessible.name: "Remeshing hull · " + currentText
            rows: panel.hulls.map(h => Object.assign({id:JSON.stringify([h.hull, h.instance])}, h))
        }
        Label {
            Layout.fillWidth: true
            Layout.topMargin: Theme.gap
            wrapMode: Text.Wrap
            color: Theme.muted
            text: "Remeshing group"
        }
        GuideCombo {
            id: groups
            objectName: "batchHullGroup"
            model: ["Automatic"].concat(panel.batch?.groups || [], ["New group…"])
            currentValue: panel.hull?.group || "Automatic"
            Accessible.name: "Remeshing group · " + currentText
            onActivated: index => {
                if (index === count - 1) newGroup.begin("")
                else panel.assign(panel.hull, index === 0 ? "" : currentText)
                currentValue = Qt.binding(() => panel.hull?.group || "Automatic")
            }
        }
        BatchNameDialog {
            id: newGroup
            title: "New remeshing group"
            verb: "Create"
            fieldName: "batchGroupName"
            acceptName: "createBatchGroup"
            submit: name => panel.assign(panel.hull, name)
            onClosed: groups.forceActiveFocus()
        }
        Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            color: Theme.muted
            text: panel.hull?.group ? "Remesh only with other hulls in this group."
                : "Group touching hulls automatically."
        }
    }
}
