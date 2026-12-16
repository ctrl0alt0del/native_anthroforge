import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: fitOverlay
    required property var viewport
    readonly property var s: App.meshFit.state
    readonly property bool active: !!s.active && !!s.visible && !!s.current && !!s.ready
    readonly property bool handles: active && s.docked && s.tool === "Adjust"
    readonly property var points: handles ? s.nodes : []
    readonly property var screen: {
        const matrix = viewport.cameraTransform, distance = viewport.distance
        const size = width + height
        return points.map(p => viewport.projectPoint(p[0], p[1], p[2]))
    }
    function nearest(x, y) {
        let best = 14, index = -1
        screen.forEach((p, i) => {
            const d = Math.hypot(p.x - x, p.y - y)
            if (d < best) { best = d; index = i }
        })
        return index
    }
    Canvas {
        id: graph
        visible: fitOverlay.handles; anchors.fill: parent
        property var coords: fitOverlay.screen
        onCoordsChanged: requestPaint()
        onPaint: {
            const c = getContext("2d")
            c.reset()
            if (fitOverlay.handles) fitOverlay.s.lines.forEach((line, i) => draw(c, line, i))
        }
        function draw(c, line, i) {
            c.beginPath()
            for (const index of line) {
                const p = coords[index]
                if (!p) return
                c.lineTo(p.x, p.y)
            }
            c.strokeStyle = fitOverlay.s.disabled.includes(i) ? "#80868b" : "#ffe6ad"
            c.lineWidth = 2
            c.stroke()
        }
    }
    Repeater {
        model: fitOverlay.screen
        Rectangle {
            required property var modelData
            x: modelData.x - width/2; y: modelData.y - height/2
            width: 11; height: width; radius: width/2
            color: "#ffdb91"; border.color: "#462d1c"; border.width: 2
        }
    }
    Repeater {
        model: fitOverlay.active ? fitOverlay.s.marks : []
        Rectangle {
            required property var modelData
            readonly property point p: {
                const matrix = fitOverlay.viewport.cameraTransform
                return fitOverlay.viewport.projectPoint(modelData[0],modelData[1],modelData[2])
            }
            x: p.x - 6; y: p.y - 6; width: 12; height: 12; radius: 6
            color: Theme.accent; border.color: Theme.background
        }
    }
    MouseArea {
        id: pointer; anchors.fill: parent; acceptedButtons: Qt.LeftButton
        enabled: fitOverlay.active && !fitOverlay.s.busy && fitOverlay.s.tool !== "Select"
        property real initial: 0
        property int control: -1
        property bool moved: false
        onPressed: mouse => {
            initial = mouse.x
            moved = false
            control = fitOverlay.nearest(mouse.x, mouse.y)
            if (fitOverlay.handles && control < 0) mouse.accepted = false
        }
        onPositionChanged: mouse => {
            if (!pressed || !["Turn", "Move", "Adjust"].includes(fitOverlay.s.tool)) return
            moved = true
            apply(mouse, false)
        }
        onReleased: mouse => {
            if (moved || !["Turn", "Adjust"].includes(fitOverlay.s.tool)) apply(mouse, true)
        }
        onCanceled: App.meshFit.cancelDrag()
        function apply(mouse, finish) {
            const ray = fitOverlay.viewport.worldRay(mouse.x, mouse.y)
            App.meshFit.gesture(ray, control, (mouse.x - initial) * .01, finish)
        }
    }
    Rectangle {
        visible: fitOverlay.active && !!fitOverlay.s.docked
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom; anchors.bottomMargin: App.runtime.state.diagnostics ? 62 : 40
        color: Theme.panel; radius: Theme.radius
        width: tools.implicitWidth + Theme.gap * 2; height: tools.implicitHeight + Theme.gap
        RowLayout {
            id: tools; anchors.centerIn: parent; spacing: Theme.compactGap
            Repeater {
                model: ["Select", "Adjust", "Keep", "Remove", "Tip", "Project"]
                UiButton {
                    required property string modelData
                    text: modelData; checked: fitOverlay.s.tool === modelData
                    flatStyle: !checked
                    onClicked: App.meshFit.option("tool", modelData)
                }
            }
        }
    }
}
