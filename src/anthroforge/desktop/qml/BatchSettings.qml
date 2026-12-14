import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property var dataRows
    required property var source
    required property var removedBatches
    readonly property string preferred: source?.draft?.batch || ""
    readonly property var batch: selector.selectedRow
    readonly property string batchId: batch?.id || ""
    readonly property int topic: topicsBar.currentIndex
    readonly property var topics: ["Surface", "Passes", "Remesh"]
    readonly property bool compact: width < 204
    Layout.fillWidth: true
    spacing: Theme.gap
    enabled: !App.runtime.state.waiting
    onPreferredChanged: if (preferred) selectBatch(preferred)
    onBatchIdChanged: if (rename.visible) rename.reject()

    function selectBatch(key) {
        selector.selectedId = key
    }
    function configure(fields) {
        return App.runtime.run("guide.batch.configure", Object.assign({batch_id:batchId}, fields))
    }
    GuideBatchDialog {
        id: chooser
        onCreated: key => {
            panel.selectBatch(key)
            topicsBar.currentIndex = 0
        }
    }
    Label {
        objectName: "pendingBatchRemovals"
        visible: panel.removedBatches.length > 0
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        color: Theme.accent
        text: "Removal pending rebuild · " + panel.removedBatches.join(", ")
    }
    Label {
        visible: !panel.batch
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        color: Theme.muted
        text: "Add an SCP from the tree or create a batch here."
    }
    UiButton {
        objectName: "createFirstGuideBatch"
        visible: !panel.batch
        Layout.fillWidth: true
        text: "New batch…"
        glyph: "plus"
        onClicked: chooser.choose("")
    }
    RowLayout {
        visible: !!panel.batch
        Layout.fillWidth: true
        spacing: Theme.compactGap
        GuideChoice {
            id: selector
            objectName: "guideBatchSelector"
            rows: panel.dataRows
            font.weight: Font.DemiBold
            Accessible.name: "Batch · " + currentText
        }
        ToolIcon {
            id: actions
            objectName: "guideBatchActions"
            text: "Batch actions"
            glyph: "more"
            implicitWidth: Theme.controlHeight
            ToolTip.visible: !menu.visible && (hovered || visualFocus)
            onClicked: menu.popup(actions, 0, height)
            UiMenu {
                id: menu
                UiMenuItem {
                    objectName: "newGuideBatch"
                    text: "New batch…"
                    onTriggered: chooser.choose("")
                }
                UiMenuItem {
                    objectName: "renameGuideBatch"
                    text: "Rename batch…"
                    onTriggered: rename.begin(panel.batch.label)
                }
                UiMenuItem {
                    objectName: "deleteGuideBatch"
                    text: "Delete batch…"
                    onTriggered: chooser.choose("", "", panel.batch)
                }
            }
        }
    }
    BatchNameDialog {
        id: rename
        title: "Rename batch"
        verb: "Rename"
        fieldName: "batchName"
        acceptName: "saveBatchName"
        submit: name => panel.configure({label:name})
        onClosed: selector.forceActiveFocus()
    }
    GridLayout {
        visible: !!panel.batch
        Layout.fillWidth: true
        columns: panel.compact ? 1 : 2
        rowSpacing: Theme.compactGap
        columnSpacing: Theme.gap
        Label {
            readonly property int members: panel.batch?.members.length ?? 0
            readonly property int hulls: panel.batch?.hulls.length ?? 0
            Layout.fillWidth: true
            color: Theme.muted
            text: members + (members === 1 ? " SCP" : " SCPs") + " · " + hulls + (hulls === 1 ? " hull" : " hulls")
            wrapMode: Text.Wrap
        }
        Label {
            objectName: "batchState"
            color: panel.batch?.pending ? Theme.accent : Theme.muted
            text: panel.batch?.pending ? "Pending rebuild" : "Applied"
        }
    }
    UiTabBar {
        id: topicsBar
        visible: !!panel.batch && !panel.compact
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        Repeater {
            model: panel.topics
            UiTabButton {
                required property string modelData
                objectName: "batchTopic" + modelData
                text: modelData
                horizontalPadding: Theme.compactGap
            }
        }
    }
    UiCombo {
        objectName: "batchTopic"
        visible: !!panel.batch && panel.compact
        Layout.fillWidth: true
        Layout.minimumWidth: 0
        model: panel.topics
        currentIndex: topicsBar.currentIndex
        Accessible.name: "Batch settings · " + currentText
        onActivated: index => topicsBar.currentIndex = index
    }
    BatchSurface {
        compact: panel.compact
        visible: !!panel.batch && topicsBar.currentIndex === 0
        batch: panel.batch
        onConfigure: fields => panel.configure(fields)
    }
    BatchMembers {
        visible: !!panel.batch && topicsBar.currentIndex === 1
        batch: panel.batch
    }
    BatchRemesh {
        visible: !!panel.batch && topicsBar.currentIndex === 2
        batch: panel.batch
    }
}
