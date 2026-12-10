import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// The Bindings topic of a standalone hook (specification_052 §6, Q45): its effect, what it
// follows (an object, or a graph control picked with the eyedropper) and every bound element
// with its weight.
ColumnLayout {
    id: panel
    required property var item
    readonly property var parents: { const revision = App.runtime.state.revision; return App.construction.ordinaryParents(); }
    readonly property var followed: App.selection.treeRows.find(row => row.id === panel.item.follow) || null
    readonly property bool graphFollow: !!followed && !!followed.primitive && followed.primitive.kind === "GRAPH"
    readonly property bool picking: App.graphPicker.active && App.graphPicker.field === "part"
    Layout.fillWidth: true; spacing: Theme.gap
    UiSection {
        title: "Effect"
        UiCheck {
            objectName: "hookEnabled"; text: "Enabled"; checked: panel.item.enabled !== false
            onClicked: App.authoring.edit("hook.update", {control: panel.item.id, enabled: checked})
        }
        NumericSetting {
            objectName: "hookInspectorStrength"; label: "Strength"; decimals: 2; minimum: 0; maximum: 1; step: 0.05
            value: panel.item.strength ?? 1
            onEdited: value => App.authoring.edit("hook.update", {control: panel.item.id, strength: value})
        }
        UiButton {
            text: "Rebind here"; hint: "Keep everything where it is now, with the hook at its current place"
            Layout.fillWidth: true; onClicked: App.authoring.edit("hook.rebind", {control: panel.item.id})
        }
    }
    UiSection {
        title: "Follows"
        UiCombo {
            objectName: "hookFollow"; Accessible.name: "Follows"; Layout.fillWidth: true
            model: panel.parents; textRole: "name"; valueRole: "id"
            currentIndex: indexOfValue(panel.item.follow || "")
            onActivated: App.authoring.edit("hook.follow", {control: panel.item.id, entity: currentValue})
        }
        RowLayout {
            visible: panel.graphFollow; Layout.fillWidth: true
            UiField {
                objectName: "hookFollowControl"; Layout.fillWidth: true; readOnly: true; Accessible.name: "Followed control"
                text: panel.picking ? "Pick a control in the viewport…" : panel.item.follow_part ? "Control " + panel.item.follow_part : "The whole object"
            }
            ToolIcon {
                objectName: "hookFollowPick"; glyph: "eyedropper"; checked: panel.picking
                implicitWidth: 30; implicitHeight: Theme.controlHeight; glyphSize: 16
                text: panel.picking ? "Cancel picking (Esc)" : "Pick the control to follow in the viewport"
                onClicked: panel.picking ? App.graphPicker.cancel()
                    : App.graphPicker.start(panel.item.follow, "hook.follow", {control: panel.item.id, entity: panel.item.follow}, "part", [panel.item.follow])
            }
        }
    }
    UiSection {
        title: "Moves"
        hint: "Link more with the Hook tool below the viewport."
        Label { visible: !App.hookTools.hookElements.length; text: "This hook moves nothing yet."; color: Theme.muted }
        HookWeights { hook: panel.item.id || ""; elements: App.hookTools.hookElements }
    }
}
