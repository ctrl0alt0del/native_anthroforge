import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Layouts

// A dialog's action row, right-aligned with the dialog's own padding.
Item {
    default property alias buttons: row.data
    implicitHeight: row.implicitHeight + Theme.sectionGap + Theme.gap
    implicitWidth: row.implicitWidth + 2 * Theme.sectionGap
    RowLayout {
        id: row
        anchors.right: parent.right; anchors.rightMargin: Theme.sectionGap
        anchors.top: parent.top; anchors.topMargin: Theme.gap
        spacing: Theme.gap
    }
}
