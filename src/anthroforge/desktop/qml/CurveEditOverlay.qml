import AnthroForge.Desktop 1.0
import QtQuick

Item {
    id: overlay
    required property var viewport
    readonly property var camera: [viewport.cameraState, viewport.distance, width, height]
    readonly property var selectedKeys: App.authoring.selectedKeys
    readonly property var hidden: App.runtime.state.hidden_categories
    readonly property var locked: App.runtime.state.unpickable_categories
    property string hoveredKey: ""

    function project(world) {
        const cameraState = camera
        return viewport.pointInFront(world) ? viewport.projectPoint(...world) : null
    }
    function category(row) { return row.part === "position" ? "points" : "handles" }
    function handles() {
        if (!visible) return []
        return App.authoring.componentRows.filter(row =>
            ["position", "left", "right"].includes(row.part) && !hidden.includes(category(row)))
    }
    function hit(x, y) {
        let best = null, nearest = Infinity
        for (let i = 0; i < markers.count; i++) {
            const marker = markers.itemAt(i)
            if (!marker || !marker.visible || locked.includes(category(marker.modelData))) continue
            const distance = Math.hypot(x - marker.center.x, y - marker.center.y)
            if (distance <= 8 && (distance < nearest || (distance === nearest && marker.z > best.z))) {
                best = marker
                nearest = distance
            }
        }
        return best ? best.modelData.key : ""
    }
    Canvas {
        id: strokes
        anchors.fill: parent
        readonly property var layers: App.authoring.visualLayers
        readonly property var camera: overlay.camera
        onCameraChanged: requestPaint()
        onLayersChanged: requestPaint()
        onVisibleChanged: if (visible) requestPaint()
        function draw(ctx, points, color, strokeWidth) {
            ctx.beginPath()
            for (let i = 0; i + 1 < points.length; i += 2) {
                const start = overlay.project(points[i]), end = overlay.project(points[i + 1])
                if (!start || !end) continue
                ctx.moveTo(start.x, start.y)
                ctx.lineTo(end.x, end.y)
            }
            ctx.lineWidth = strokeWidth
            ctx.strokeStyle = color
            ctx.stroke()
        }
        onPaint: {
            const ctx = getContext("2d")
            ctx.clearRect(0, 0, width, height)
            draw(ctx, layers.links || [], Theme.muted, 1)
            draw(ctx, layers.curves || [], Theme.panel, 4)
            draw(ctx, layers.curves || [], Theme.curveColor, 2)
        }
    }
    Repeater {
        id: markers
        model: overlay.handles()
        Rectangle {
            required property var modelData
            readonly property var center: overlay.project(modelData.world)
            readonly property bool pointHandle: modelData.part === "position"
            readonly property bool selected: overlay.selectedKeys.includes(modelData.key)
            objectName: "curveEditHandle"
            visible: !!center
            z: (selected ? 2 : 0) + (pointHandle ? 1 : 0)
            width: pointHandle ? 10 : 8; height: width
            x: center ? center.x - width / 2 : 0; y: center ? center.y - height / 2 : 0
            radius: pointHandle ? width / 2 : 0
            rotation: pointHandle ? 0 : 45
            color: pointHandle ? Theme.curvePointColor : Theme.handleColor
            border.width: selected || overlay.hoveredKey === modelData.key ? 2 : 1
            border.color: selected || overlay.hoveredKey === modelData.key ? Theme.text : Theme.panel
        }
    }
}
