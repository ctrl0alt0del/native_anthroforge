import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// One labelled number on the shared value column: drag to adjust, click to type. The edit is one
// undo step, published when the drag or typing finishes.
GridLayout {
    id: row
    readonly property bool stacked: width < 200
    columns: stacked ? 2 : 3
    property string label: ""
    property string unit: ""
    property string hint: ""
    property real value: 0
    property int decimals: 2
    property real step: NaN
    property real minimum: -Infinity
    property real maximum: Infinity
    signal edited(real value)
    Layout.fillWidth: true
    Layout.preferredWidth: 0
    columnSpacing: Theme.gap; rowSpacing: Theme.compactGap
    Label {
        Layout.columnSpan: row.stacked ? 2 : 1
        text: row.label; color: Theme.muted; font.pixelSize: 11
        Layout.fillWidth: true; Layout.minimumWidth: 0; wrapMode: Text.WordWrap
        ToolTip.visible: labelHover.hovered && !!row.hint; ToolTip.text: row.hint; ToolTip.delay: 500
        HoverHandler { id: labelHover }
    }
    UiNumberField {
        Layout.preferredWidth: 88; Layout.fillWidth: row.stacked
        horizontalAlignment: TextInput.AlignRight
        live: false; value: row.value; decimals: row.decimals
        step: isNaN(row.step) ? (decimals === 0 ? 1 : Math.pow(10, -decimals)) : row.step
        minimum: row.minimum; maximum: row.maximum
        Accessible.name: row.label
        onEdited: v => row.edited(v)
    }
    Label { visible: !!row.unit; text: row.unit; color: Theme.muted; font.pixelSize: 11; Layout.preferredWidth: 22 }
}
