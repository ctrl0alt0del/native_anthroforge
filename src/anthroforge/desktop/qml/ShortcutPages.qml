import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Pane {
    id: pages
    required property var topics
    property int index: 0
    readonly property string current: topics[index] || topics[0] || ""
    Layout.fillWidth: true
    padding: Theme.compactGap
    background: Rectangle { radius: Theme.radius; color: Theme.field }
    contentItem: ColumnLayout {
        spacing: 0
        RowLayout {
            id: tabs
            visible: pages.availableWidth >= implicitWidth; spacing: 2
            Repeater {
                model: pages.topics
                UiButton {
                    required property string modelData
                    required property int index
                    objectName: pages.objectName + modelData
                    text: modelData; checked: pages.index === index
                    flatStyle: true; Accessible.role: Accessible.PageTab; Accessible.selected: checked
                    onClicked: pages.index = index
                }
            }
        }
        UiCombo {
            visible: !tabs.visible; Layout.fillWidth: true; Layout.minimumWidth: 0
            objectName: pages.objectName + "Menu"; model: pages.topics
            hint: pages.Accessible.name; currentIndex: pages.index
            onActivated: index => pages.index = index
        }
    }
}
