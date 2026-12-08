import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    objectName: "shortcutPolicies"
    required property var adapter
    Component.onCompleted: adapter.filter("")
    Layout.fillWidth: true; spacing: Theme.inset
    Label {
        text: panel.adapter.ownerName ? "Owner · " + panel.adapter.ownerName : panel.adapter.scopeOptions.length > 2
              ? "Choose the SCP whose descendants this shortcut controls." : "This shortcut needs an SCP target to edit attachments."
        Layout.fillWidth: true; wrapMode: Text.WordWrap; color: Theme.text; font.weight: Font.DemiBold
    }
    UiCombo {
        objectName: "shortcutAttachmentScope"; Layout.fillWidth: true
        visible: panel.adapter.scopeOptions.length > 2 || !!panel.adapter.scopeIdentity
        model: panel.adapter.scopeOptions; textRole: "label"
        hint: "Attachment scope. Changing scope clears this shortcut’s previous attachment overrides."
        currentIndex: Math.max(0, model.findIndex(v => v.id === panel.adapter.scopeIdentity))
        onActivated: index => { if (model[index].id !== panel.adapter.scopeIdentity) panel.adapter.setScope(model[index].id) }
    }
    UiCheck {
        visible: !!panel.adapter.ownerName; text: "Preserve owner attachment location"
        Layout.fillWidth: true; checked: panel.adapter.preserveOwner; onClicked: panel.adapter.setBacksolve(checked)
        ToolTip.visible: hovered; ToolTip.text: "Keep the owner’s anchor in place while editing this shortcut."
    }
    Pane {
        visible: !!panel.adapter.ownerName
        Layout.fillWidth: true; padding: Theme.gap
        background: Rectangle { color: Theme.canvas; radius: Theme.radius }
        contentItem: ColumnLayout {
            spacing: Theme.gap
            Label { text: "Descendant attachment"; color: Theme.text; font.weight: Font.DemiBold }
            RowLayout {
                Layout.fillWidth: true; spacing: Theme.compactGap
                UiCombo {
                    id: child; objectName: "policyDescendant"; Layout.fillWidth: true; Layout.minimumWidth: 0; visible: count > 0
                    model: panel.adapter.descendants; textRole: "label"; valueRole: "target"
                    hint: "Child whose attachment settings apply during this shortcut"
                }
                ToolIcon {
                    id: searchToggle; glyph: "search"; text: "Find a descendant"; checkable: true
                    visible: child.count > 6 || checked
                    onClicked: { if (checked) search.forceActiveFocus(); else search.clear() }
                }
            }
            UiField {
                visible: searchToggle.checked; id: search; objectName: "policyDescendantSearch"
                Layout.fillWidth: true; placeholderText: "Find a descendant"
                onTextChanged: panel.adapter.filter(text)
            }
            Label {
                visible: !child.count; text: search.text ? "No matching descendants." : "This SCP has no descendants."
                Layout.fillWidth: true; color: Theme.muted; wrapMode: Text.WordWrap
            }
            Repeater {
                model: panel.adapter.descendants
                Loader {
                    id: entry
                    required property string target
                    required property var policy
                    active: child.currentValue === target; visible: active; Layout.fillWidth: true
                    sourceComponent: ColumnLayout {
                        spacing: Theme.gap
                        ShortcutPages {
                            id: groups; objectName: "policyFields"; topics: ["Anchors", "Rotation"]
                            Accessible.name: "Descendant attachment fields"
                        }
                        Repeater {
                            model: groups.current === "Anchors" ? [
                                {key:"parent_anchor", label:"Parent anchor", values:["KEEP","SURFACE_NEAREST","OBJECT_ORIGIN"]},
                                {key:"child_anchor", label:"Child anchor", values:["KEEP","FACE_CENTER","VERTEX_NEAREST","OBJECT_ORIGIN"]}
                            ] : [
                                {key:"follow_rotation", label:"Follow rotation", values:["KEEP","ENABLED","DISABLED"]},
                                {key:"strategy", label:"Rotation strategy", values:["KEEP","AUTO","STABLE_SURFACE","DEFORMATION_FLOW"]}
                            ]
                            GridLayout {
                                required property var modelData
                                columns: width >= 214 ? 2 : 1; columnSpacing: Theme.gap; rowSpacing: Theme.compactGap
                                Layout.fillWidth: true
                                Label { text: modelData.label; color: Theme.muted; Layout.preferredWidth: 92 }
                                UiCombo {
                                    objectName: "policy_" + modelData.key; Layout.fillWidth: true; Layout.minimumWidth: 0
                                    model: modelData.values; enumLabels: true; hint: modelData.label
                                    currentIndex: model.indexOf(entry.policy[modelData.key])
                                    onActivated: index => panel.adapter.override(entry.target, modelData.key, model[index])
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
