import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls

Canvas {
    id: ink
    required property var state
    required property var viewport
    readonly property var shapes: state.shapes || []
    onShapesChanged: requestPaint()
    onVisibleChanged: requestPaint()
    Connections {
        target: ink.viewport
        function onCameraStateChanged() { ink.requestPaint() }
        function onDistanceChanged() { ink.requestPaint() }
    }
    function screen(p) { return viewport.projectPoint(p[0], p[1], p[2]) }
    function projectPath(ctx, points) {
        ctx.beginPath()
        for (let i = 0; i < points.length; i++) {
            const p = screen(points[i])
            if (i) ctx.lineTo(p.x,p.y)
            else ctx.moveTo(p.x,p.y)
        }
    }
    function line(ctx, points, color, thickness, fill) {
        projectPath(ctx, points)
        if (fill) {
            ctx.closePath()
            ctx.fillStyle = fill
            ctx.fill()
        }
        ctx.strokeStyle = color
        ctx.lineWidth = thickness
        ctx.stroke()
    }
    function paintPart(ctx, part) {
        if (part.outline) line(ctx, part.outline, "#61e3ca", 1.5, "rgba(36,188,159,0.26)")
        line(ctx, part.path, part.outline ? "#fcfaf2" : "#ffc17c", 2, "")
        if (!part.ends) return
        for (const end of part.ends) line(ctx, end, "#ffe192", 4, "")
        for (let i = 0; i < part.path.length; i += Math.max(1, Math.floor(part.path.length / 10))) {
            line(ctx, [part.path[i], part.tips[i]], "#66ffe7", 3, "")
            line(ctx, [part.base[i], part.path[i]], "#ffac68", 3, "")
        }
    }
    onPaint: {
        const ctx = getContext("2d")
        ctx.clearRect(0,0,width,height)
        for (const part of shapes) paintPart(ctx, part)
        for (const row of state.findings || []) {
            if (!row.missed) continue
            const p = screen(row.position)
            ctx.strokeStyle = "#ffad6d"
            ctx.beginPath()
            ctx.arc(p.x,p.y,9,0,2*Math.PI)
            ctx.stroke()
        }
    }
    Repeater {
        model: ink.state.roots || []
        Rectangle {
            required property var modelData
            objectName: "muscleRoot_" + modelData.index + "_" + modelData.choice
            readonly property point projected: {
                const camera = ink.viewport.cameraState, distance = ink.viewport.distance
                return ink.screen(modelData.position)
            }
            x: projected.x - width / 2; y: projected.y - height / 2
            width: 24; height: 24; radius: 12
            color: modelData.selected ? "#4ee7bc" : "#ffe192"
            border.color: "#16343a"
            Label { anchors.centerIn: parent; text: parent.modelData.choice + 1; color: "#13212c" }
            MouseArea {
                anchors.fill: parent
                onClicked: App.drawingTools.muscleAction("root", {index:parent.modelData.index, choice:parent.modelData.choice})
            }
        }
    }
}
