import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: row
    required property string label
    required property real amount
    property real from: 0
    property real to: 1
    property real scale: 100
    property string suffix: "%"
    signal chosen(real value)
    Layout.fillWidth: true
    spacing: 0
    RowLayout {
        Layout.fillWidth: true
        Label { text: row.label; Layout.fillWidth: true; color: Theme.text }
        TextField {
            id: box
            Accessible.name: row.label
            Layout.preferredWidth: 60
            horizontalAlignment: Text.AlignRight
            color: Theme.accent
            selectByMouse: true
            validator: DoubleValidator { bottom: row.from*row.scale; top: row.to*row.scale; locale: "C" }
            text: Number(((bar.pressed ? bar.value : row.amount)*row.scale).toFixed(2)).toString()
            onEditingFinished: {
                if (acceptableInput) row.chosen(Number(text)/row.scale)
                text = Qt.binding(() => Number(((bar.pressed ? bar.value : row.amount)*row.scale).toFixed(2)).toString())
            }
        }
        Label { color: Theme.muted; text: row.suffix }
    }
    Slider {
        id: bar
        Accessible.name: row.label
        Layout.fillWidth: true
        from: row.from; to: row.to; value: row.amount
        stepSize: 1/row.scale
        onPressedChanged: if (!pressed) row.chosen(value)
        onMoved: if (!pressed) row.chosen(value)
    }
}
