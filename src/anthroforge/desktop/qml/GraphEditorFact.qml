import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// A read-only fact on the value column.
RowLayout {
    id: row
    property string label: ""
    property string value: ""
    property color valueColor: Theme.text
    Layout.fillWidth: true
    spacing: Theme.gap
    Label { text: row.label; color: Theme.muted; font.pixelSize: 11; Layout.fillWidth: true; Layout.minimumWidth: 0; elide: Text.ElideRight }
    Label { text: row.value; color: row.valueColor; horizontalAlignment: Text.AlignRight; font.features: { "tnum": 1 } }
}
