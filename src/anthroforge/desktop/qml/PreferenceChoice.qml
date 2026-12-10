import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: setting
    required property string controlName
    required property string label
    required property var choices
    required property int selected
    property string hint
    signal chosen(int index)
    Layout.fillWidth: true
    spacing: Theme.compactGap
    Label { text: setting.label; color: Theme.text; Layout.fillWidth: true; wrapMode: Text.Wrap }
    UiCombo {
        objectName: setting.controlName
        Accessible.name: setting.label
        model: setting.choices; currentIndex: setting.selected
        Layout.fillWidth: true; hint: setting.hint
        onActivated: index => setting.chosen(index)
    }
}
