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
    readonly property var presets: ["General","Hands","Feet"]
    Layout.fillWidth: true; spacing: Theme.gap
    enabled: !App.runtime.state.waiting
    onPreferredChanged: if (preferred) selector.selectedId = preferred
    function configure(fields) {
        return App.runtime.run("guide.batch.configure", Object.assign({batch_id:batch.id}, fields))
    }
    function fields(smoothing) {
        return smoothing ? [["sigma","Gaussian σ · cells",0.1],["radius","Radius factor",0.1],
                            ["iterations","Iterations",1],["relaxation","Relaxation",0.01]]
                         : [["pitch","Voxel pitch · mm",0.1],["level","Contour level",0.01],
                            ["density","Vertices / cm²",0.1],["edge","Target edge · mm",0.1]]
    }
    component Parameter: NumericSetting {
        required property var modelData
        readonly property string key: modelData[0]
        objectName: "batch_" + key; live: false
        label: modelData[1]; step: modelData[2]
        stacked: panel.width < 200
        minimum: key === "iterations" || key === "relaxation" ? 0 : 0.001
        maximum: key === "level" ? 0.999 : key === "relaxation" ? 1 : Infinity
        decimals: key === "iterations" ? 0 : 3
        value: panel.batch?.surface[key] ?? 0
        onEdited: value => panel.configure({surface:{[key]: decimals ? value : Math.round(value)}})
    }
    GuideBatchDialog {
        id: chooser
        onCreated: key => selector.selectedId = key
    }
    Label {
        objectName: "pendingBatchRemovals"
        visible: panel.removedBatches.length > 0
        Layout.fillWidth: true
        wrapMode: Text.Wrap
        color: Theme.accent
        text: "Removal pending rebuild · " + panel.removedBatches.join(", ")
    }
    RowLayout {
        Layout.fillWidth: true
        GuideChoice {
            id: selector
            objectName: "guideBatchSelector"
            rows: panel.dataRows
        }
        UiButton {
            objectName: "newGuideBatch"; text: panel.batch ? "New" : "New batch"
            onClicked: chooser.choose("")
        }
    }
    Label {
        Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted
        text: !panel.batch ? "Choose Batched Follow Geometry on an SCP or add it from the tree."
            : panel.batch.members.length + " SCPs · " + panel.batch.hulls.length + " hulls · "
              + (panel.batch.pending ? "Pending rebuild" : "Applied")
    }
    ColumnLayout {
        visible: !!panel.batch; Layout.fillWidth: true; spacing: Theme.compactGap
        Label { text: "Surface preset"; color: Theme.muted }
        RowLayout {
            Layout.fillWidth: true
            UiCombo {
                objectName: "batchPreset"; Layout.fillWidth: true; Layout.minimumWidth: 0
                model: panel.presets
                currentIndex: panel.presets.indexOf(panel.batch?.preset || "")
                onActivated: panel.configure({preset:currentText})
            }
            UiButton {
                objectName: "resetBatchPreset"; text: "Reset"
                enabled: !!panel.batch?.modified
                onClicked: panel.configure({preset:panel.batch.preset})
            }
        }
        Label { visible: !!panel.batch?.modified; text: "Modified preset"; color: Theme.muted }
        Repeater { model: panel.fields(false); delegate: Parameter {} }
        UiSection {
            title: "Smoothing"; expanded: false
            Repeater { model: panel.fields(true); delegate: Parameter {} }
        }
        UiSection {
            title: "Members & passes"; expanded: false
            BatchMembers { batch: panel.batch }
            UiField {
                Layout.fillWidth: true
                placeholderText: "Rename batch"
                onAccepted: if (text.trim() && panel.configure({label:text})) clear()
            }
            UiButton {
                objectName: "deleteGuideBatch"; text: "Delete batch…"; Layout.fillWidth: true
                onClicked: chooser.choose("", "", panel.batch)
            }
        }
    }
}
