import QtQuick

// Resolve the display and the next edit from the same ID across model refreshes.
GuideCombo {
    required property var rows
    property string selectedId: ""
    readonly property var selectedRow: rows.find(row => row.id === selectedId) || rows[0]

    visible: !!selectedRow
    model: rows
    textRole: "label"
    valueRole: "id"
    currentValue: selectedRow?.id ?? ""
    onRowsChanged: if (!selectedId && rows.length) selectedId = rows[0].id
    onActivated: index => selectedId = rows[index].id
}
