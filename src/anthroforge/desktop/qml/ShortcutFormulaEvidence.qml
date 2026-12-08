import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: row
    required property var value
    required property var adapter
    required property bool expanded
    signal toggled()
    height: implicitHeight; spacing: Theme.compactGap
    UiButton {
        text: row.value.expression; hint: row.value.target.label || "Formula details"
        flatStyle: true; alignLeft: true; glyph: row.expanded ? "chevron-down" : "chevron-right"
        checked: row.expanded; onClicked: row.toggled(); Layout.fillWidth: true
    }
    ColumnLayout {
        visible: row.expanded; Layout.fillWidth: true; spacing: Theme.compactGap
        ShortcutDetail { label: "Target"; value: (row.value.target.object_name || "Missing")+" / "+(row.value.target.label || "Unavailable") }
        ShortcutDetail { label: "Accepted"; value: row.value.result ? String(row.value.result.value)+" · "+row.value.result.status : "Unavailable" }
        ShortcutDetail { label: "Evidence"; value: row.value.evidence_note || (row.value.captured_revision === null ? "Captured inputs unavailable" : "Captured revision "+row.value.captured_revision) }
        ShortcutDetail { label: "Evaluated"; value: row.value.evaluated_expression ?? "Expression evidence unavailable" }
        ShortcutDetail { visible: !!row.value.result?.error || !row.value.enabled; label: "Failure"; value: row.value.result?.error || (row.value.enabled ? "None" : "Formula disabled") }
        ListView {
            Layout.fillWidth: true; visible: count > 0; Layout.preferredHeight: Math.min(112, count * 54); clip: true
            model: row.value.inputs; ScrollBar.vertical: ScrollBar { policy: ScrollBar.AlwaysOn }
            delegate: ColumnLayout {
                required property var modelData
                width: ListView.view.width-14; height: 54; spacing: 0
                Label { text: modelData.name+" · "+(modelData.object_name || modelData.label || "Missing"); color: Theme.text; elide: Text.ElideMiddle; Layout.fillWidth: true }
                Label { text: "Current: "+String(modelData.value ?? "unavailable")+" · Captured: "+(modelData.captured_available ? String(modelData.captured_value) : "unavailable"); color: Theme.muted; elide: Text.ElideRight; Layout.fillWidth: true }
                Label { text: (modelData.numeric_type || "")+" · "+(modelData.dimension==="LENGTH" ? "metres" : modelData.dimension==="ANGLE" ? "radians" : "dimensionless"); color: Theme.muted; font.pixelSize: 10; Layout.fillWidth: true }
                TapHandler { onTapped: row.adapter.navigate(modelData.reference?.target || modelData.driver,false) }
            }
        }
        ShortcutDetail { label: "Dependencies"; value: row.value.participant ? "Member of a cycle" : row.value.blocked ? "Blocked by an upstream cycle" : "Prerequisite formula outputs" }
        ListView {
            Layout.fillWidth: true; visible: count > 0; Layout.preferredHeight: Math.min(70, count * 32); clip: true
            model: row.value.causes || []; ScrollBar.vertical: ScrollBar { policy: ScrollBar.AlwaysOn }
            delegate: UiButton {
                required property var modelData
                width: ListView.view.width-14; height: 32
                text: modelData.name+" · "+modelData.status
                hint: modelData.error || "Inspect prerequisite driver"
                onClicked: row.adapter.navigate(modelData.owner,false)
            }
        }
        UiButton { text: "Locate target"; onClicked: row.adapter.navigate(row.value.target.reference.target,false) }
    }
}
