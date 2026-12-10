import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Pane {
    id: group
    required property string title
    property string hint: ""
    default property alias contents: fields.data
    Layout.fillWidth: true
    padding: Theme.inset
    background: Rectangle { radius: Theme.radius; color: Theme.field }
    contentItem: ColumnLayout {
        spacing: Theme.gap
        RowLayout {
            Layout.fillWidth: true
            Label {
                text: group.title
                Layout.fillWidth: true
                wrapMode: Text.Wrap
                color: Theme.text
                font.weight: Font.DemiBold
            }
            UiHelp { visible: !!group.hint; explanation: group.hint }
        }
        ColumnLayout { id: fields; Layout.fillWidth: true; spacing: Theme.gap }
    }
}
