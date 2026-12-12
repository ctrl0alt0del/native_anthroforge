import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property var guides
    property string selected: ""
    readonly property bool editable: !App.runtime.state.waiting
    Layout.fillWidth: true
    spacing: Theme.gap

    Label { text: "Parent SCP"; color: Theme.text }
    UiCombo {
        objectName: "combinedPassParent"
        Layout.fillWidth: true
        model: [{label:"Choose parent SCP…", id:""}].concat(panel.guides?.parents || [])
        textRole: "label"; valueRole: "id"
        currentIndex: Math.max(0, model.findIndex(p => p.id === panel.selected))
        onActivated: panel.selected = currentValue
    }
    UiField {
        id: passName
        objectName: "combinedPassLabel"
        Layout.fillWidth: true
        placeholderText: "Pass name (optional)"
        onAccepted: if (createButton.enabled) createButton.createPass()
    }
    UiButton {
        id: createButton
        objectName: "createCombinedPass"
        text: "Create combined pass"
        enabled: panel.editable && !!panel.selected && panel.guides.parents.some(p => p.id === panel.selected)
        Layout.fillWidth: true
        function createPass() {
            App.runtime.run("guide.pass.create", {parent:panel.selected, label:passName.text})
            passName.clear()
        }
        onClicked: createPass()
    }
    Label {
        Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted
        text: "Use a direct child’s SCP menu to add it and its generated mirrors."
    }
    Repeater {
        model: panel.guides?.passes || []
        ColumnLayout {
            id: entry
            required property var modelData
            Layout.fillWidth: true
            spacing: Theme.compactGap
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.border }
            RowLayout {
                Layout.fillWidth: true
                Label {
                    text: entry.modelData.label; font.bold: true; color: Theme.text
                    Layout.fillWidth: true; Layout.minimumWidth: 0; wrapMode: Text.Wrap
                }
                UiButton {
                    text: "Delete"; enabled: panel.editable; flatStyle: true
                    hint: "Delete pass and release its members"
                    onClicked: App.runtime.run("guide.pass.delete", {pass_id: entry.modelData.id})
                }
            }
            Label {
                text: entry.modelData.parent_name
                Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted
            }
            Label {
                readonly property int count: entry.modelData.members.length
                readonly property int inputs: entry.modelData.physical
                text: count + (count === 1 ? " SCP · " : " SCPs · ")
                      + inputs + (inputs === 1 ? " input · " : " inputs · ") + entry.modelData.state
                Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.text
            }
            Label {
                visible: entry.modelData.density != null
                text: "Patch density  " + (entry.modelData.density ?? "") + "×"
                color: Theme.text
            }
            Label {
                visible: entry.modelData.selected_density !== entry.modelData.density
                text: "On rebuild  " + (entry.modelData.selected_density ?? "") + "×"
                color: Theme.muted
            }
            Label {
                visible: !!text
                text: entry.modelData.members.map(m => m.name).join(", ")
                Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted
            }
        }
    }
}
