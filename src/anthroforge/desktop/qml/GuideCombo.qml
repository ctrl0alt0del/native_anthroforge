import QtQuick
import QtQuick.Layouts

UiCombo {
    id: choice
    Layout.minimumWidth: 0
    Layout.fillWidth: true
    implicitHeight: Math.max(Theme.controlHeight, contentItem.implicitHeight + Theme.inset)
    contentItem: Text {
        text: choice.displayText
        textFormat: Text.PlainText
        font: choice.font
        color: choice.enabled ? Theme.text : Theme.muted
        verticalAlignment: Text.AlignVCenter
        wrapMode: Text.Wrap
    }
}
