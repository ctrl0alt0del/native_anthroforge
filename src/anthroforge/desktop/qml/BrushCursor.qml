import QtQuick

Item {
    id: brush
    required property MouseArea area
    required property real diameter
    required property color ink

    x: area.mouseX - width / 2
    y: area.mouseY - height / 2
    width: diameter
    height: width
    visible: area.enabled && area.containsMouse && diameter > 0
    // Keep the nominal diameter between a dark outside edge and a light inside edge.
    Rectangle {
        anchors.centerIn: parent
        width: brush.width + 2
        height: width
        radius: width / 2
        color: "transparent"
        border.color: Theme.background
    }
    Rectangle {
        anchors.fill: parent
        radius: width / 2
        color: "transparent"
        border.color: brush.ink
    }
    Rectangle {
        anchors.centerIn: parent
        visible: brush.width >= 9 || brush.width < 2
        width: 4
        height: width
        radius: width / 2
        color: brush.ink
        border.color: Theme.background
    }
}
