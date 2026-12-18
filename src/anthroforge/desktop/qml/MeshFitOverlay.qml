import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Item {
    id: fitOverlay
    required property var viewport
    readonly property var s: App.meshFit.state
    readonly property bool active: visible && !!s.active && !!s.visible && !!s.current && !!s.ready
    readonly property bool handles: active && s.docked && s.tool === "Adjust"
    readonly property var points: handles ? s.nodes : []
    readonly property var marks: active ? (s.marks || []) : []
    readonly property var screen: project(points)
    readonly property var markers: project(marks.map(m => m.point))
    function project(values) {
        if (!values.length) return []
        const matrix = viewport.cameraTransform, distance = viewport.distance
        const size = width + height, projection = viewport.orthographic
        const coords = values.map(p => viewport.projectPoint(p[0], p[1], p[2]))
        const rays = coords.map(p => viewport.worldRay(p.x, p.y))
        const shown = App.meshFit.visiblePoints(values, rays)
        return coords.map((p, i) => ({x:p.x, y:p.y, shown:!!shown[i]}))
    }
    function nearest(x, y) {
        let best = 14, index = -1
        screen.forEach((p, i) => {
            if (!p.shown) return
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
            let connected = false
            for (const index of line) {
                const p = coords[index]
                if (!p?.shown) { connected = false; continue }
                if (connected) c.lineTo(p.x, p.y)
                else c.moveTo(p.x, p.y)
                connected = true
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
            visible: modelData.shown
            x: modelData.x - width/2; y: modelData.y - height/2
            width: 11; height: width; radius: width/2
            color: "#ffdb91"; border.color: "#462d1c"; border.width: 2
        }
    }
    Repeater {
        model: fitOverlay.markers
        Rectangle {
            required property int index
            required property var modelData
            readonly property string kind: fitOverlay.marks[index]?.kind || ""
            visible: modelData.shown
            x: modelData.x - width / 2; y: modelData.y - height / 2
            width: 20; height: width; radius: width / 2
            color: ({keep:"#1c795a", remove:"#b6343b", tip:"#7241ad", project:"#21629c"})[kind] || Theme.panel
            border.width: 2; border.color: "white"
            Text {
                anchors.centerIn: parent; color: "white"; font.bold: true
                text: ({keep:"+", remove:"−", tip:"T", project:"P"})[parent.kind] || ""
            }
        }
    }
    MouseArea {
        id: pointer; anchors.fill: parent; acceptedButtons: Qt.LeftButton
        enabled: fitOverlay.active && !fitOverlay.s.busy && !fitOverlay.s.source_pending && fitOverlay.s.tool !== "Select"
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
