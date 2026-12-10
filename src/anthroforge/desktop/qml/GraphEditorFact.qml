import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// A read-only fact on the value column.
GridLayout {
    id: row
    columns: width < 165 ? 1 : 2
    property string label: ""
    property string value: ""
    property color valueColor: Theme.text
    Layout.fillWidth: true
    Layout.preferredWidth: 0
    columnSpacing: Theme.gap; rowSpacing: 2
    Label { text: row.label; color: Theme.muted; font.pixelSize: 11; Layout.fillWidth: true; Layout.minimumWidth: 0; wrapMode: Text.WordWrap }
    Label { text: row.value; color: row.valueColor; horizontalAlignment: row.columns === 1 ? Text.AlignLeft : Text.AlignRight; font.features: { "tnum": 1 } }
}
