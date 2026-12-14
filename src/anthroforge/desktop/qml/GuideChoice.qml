import QtQuick
import QtQuick.Layouts

// Refreshing a ComboBox model can reset an index even when the selected ID survives.
UiCombo {
    required property var rows
    property string selectedId: ""
    readonly property var selectedRow: rows.find(row => row.id === selectedId) || rows[0]

    Layout.fillWidth: true
    Layout.minimumWidth: 0
    visible: !!selectedRow
    model: rows
    textRole: "label"
    valueRole: "id"
    currentValue: selectedRow?.id ?? ""
    onRowsChanged: if (!selectedId && rows.length) selectedId = rows[0].id
    onActivated: index => selectedId = rows[index].id
}
