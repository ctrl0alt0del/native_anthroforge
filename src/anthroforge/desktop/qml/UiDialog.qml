import QtQuick
import QtQuick.Controls

Dialog {
    id: dialog
    padding: Theme.sectionGap
    background: Rectangle { color: Theme.panel; border.color: Theme.border; radius: 6 }
    header: Label { text: dialog.title; visible: !!text; padding: Theme.sectionGap; bottomPadding: Theme.compactGap; font.pixelSize: 15; font.bold: true; color: Theme.text; wrapMode: Text.Wrap }
    footer: DialogButtonBox {
        visible: count > 0
        padding: Theme.sectionGap; topPadding: Theme.gap; spacing: Theme.gap
        alignment: Qt.AlignRight
        delegate: UiButton { implicitWidth: Math.max(88, contentItem.implicitWidth+24) }
        background: Item {}
    }
}
