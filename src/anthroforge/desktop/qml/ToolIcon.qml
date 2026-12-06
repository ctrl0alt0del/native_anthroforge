import QtQuick
import QtQuick.Controls

UiButton {
    id: tool
    display: AbstractButton.IconOnly
    implicitWidth: 36; implicitHeight: 34
    flatStyle: true
    Accessible.name: text || hint
    ToolTip.text: text && hint && text !== hint ? text + " · " + hint : text || hint
    ToolTip.visible: (hovered || visualFocus) && !!ToolTip.text
    ToolTip.delay: visualFocus ? 0 : 350
}
