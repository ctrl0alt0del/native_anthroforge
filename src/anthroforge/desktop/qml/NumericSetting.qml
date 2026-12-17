import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

GridLayout {
    id: setting
    property bool stacked: false
    columns: stacked ? 1 : -1
    property string label: ""
    property string hint: ""
    property real value: 0
    property var propertyReference: ({})
    property int decimals: 4
    property bool prominent: false
    readonly property bool writable: enabled && !field.propertyLocked
    property bool length: false
    property bool mixed: false
    property bool live: true
    property real step: NaN
    property real minimum: -Infinity
    property real maximum: Infinity
    readonly property real unitFactor: length ? App.runtime.state.unit_factor : 1
    readonly property bool interacting: field.hovered || field.activeFocus || field.scrubbing
    readonly property bool scrubbing: field.scrubbing
    signal edited(real value)
    function lengthDecimals(minimumDigits) {
        const displayed = value / unitFactor
        for (let digits = minimumDigits; digits < 12; ++digits) {
            if (Number(displayed.toFixed(digits)) === displayed) return digits
        }
        return 12
    }
    function focusValue() { field.forceActiveFocus(); field.selectAll() }
    Layout.fillWidth: true
    Label { text: setting.label + (setting.length ? " · " + App.runtime.state.display_units : ""); color: setting.prominent ? Theme.text : Theme.muted; Layout.fillWidth: true; Layout.minimumWidth: 0; wrapMode: Text.Wrap; ToolTip.visible: labelHover.hovered && !!setting.hint; ToolTip.text: setting.hint; HoverHandler { id: labelHover } }
    UiNumberField {
        id: field
        Layout.fillWidth: setting.stacked
        Layout.preferredWidth: setting.prominent ? 86 : 96
        horizontalAlignment: TextInput.AlignRight; font.pixelSize: setting.prominent ? 15 : 12
        background: Rectangle {
            radius: Theme.radius; color: field.activeFocus || field.hovered ? Theme.header : Theme.field
            border.color: field.activeFocus ? Theme.focus : field.hovered ? Theme.muted : Theme.border
        }
        selectByMouse: true
        propertyReference: setting.propertyReference
        objectName: setting.objectName ? setting.objectName+"Value" : "numeric"+setting.label
        Accessible.name: setting.label
        value: setting.value/setting.unitFactor; decimals: setting.decimals
        mixed: setting.mixed; live: setting.live
        fallbackStep: setting.length ? 0.001/setting.unitFactor : 0.01
        Binding { target: field; property: "step"; when: isFinite(setting.step); value: setting.step/setting.unitFactor }
        minimum: setting.minimum/setting.unitFactor; maximum: setting.maximum/setting.unitFactor
        onEdited: value => setting.edited(value*setting.unitFactor)
    }
}
