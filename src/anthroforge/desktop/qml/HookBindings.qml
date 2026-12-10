import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// The Hooks topic of an SCP, Curve or Point (specification_052 §6, Q44): the hooks that move
// this object, one row each, and the chosen hook's strength and its weights on this object.
ColumnLayout {
    id: panel
    readonly property var rows: App.hookTools.bound
    property string chosen: ""
    readonly property var hook: rows.find(row => row.id === chosen) || rows[0] || null
    Layout.fillWidth: true; spacing: Theme.gap
    function unlink(row) {
        const elements = row.elements.map(e => ({kind: e.kind, target: e.target, part: e.part}))
        App.authoring.edit("hook.unlink", {control: row.id, elements: elements})
    }
    UiSection {
        title: "Hooks moving this object"
        hint: "Link hooks with the Hook tool below the viewport."
        Label { visible: !panel.rows.length; text: "No hook moves this object."; color: Theme.muted; wrapMode: Text.Wrap; Layout.fillWidth: true }
        Repeater {
            model: panel.rows
            RowLayout {
                id: row
                required property var modelData
                Layout.fillWidth: true; spacing: Theme.gap / 2
                UiCheck {
                    Accessible.name: "Enable " + row.modelData.name; checked: row.modelData.enabled
                    onClicked: App.authoring.edit("hook.update", {control: row.modelData.id, enabled: checked})
                }
                UiButton {
                    objectName: "hookRow_" + row.modelData.name
                    text: row.modelData.name; alignLeft: true; flatStyle: true; Layout.fillWidth: true
                    checked: panel.hook && panel.hook.id === row.modelData.id
                    onClicked: panel.chosen = row.modelData.id
                }
                ToolIcon {
                    text: "Select " + row.modelData.name; glyph: "target"; implicitWidth: 30
                    onClicked: App.selection.select(row.modelData.id)
                }
                ToolIcon {
                    text: "Unlink " + row.modelData.name + " from this object"; glyph: "close"; implicitWidth: 30
                    onClicked: panel.unlink(row.modelData)
                }
            }
        }
    }
    UiSection {
        visible: !!panel.hook
        title: panel.hook ? panel.hook.name : ""
        NumericSetting {
            objectName: "hookStrength"; label: "Strength"; decimals: 2; minimum: 0; maximum: 1; step: 0.05
            value: panel.hook ? panel.hook.strength : 1
            onEdited: value => App.authoring.edit("hook.update", {control: panel.hook.id, strength: value})
        }
        Label { text: "Weights on this object"; color: Theme.muted; font.pixelSize: 11 }
        HookWeights { hook: panel.hook ? panel.hook.id : ""; elements: panel.hook ? panel.hook.elements : []; showOwner: false }
    }
}
