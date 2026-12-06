import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls

Canvas {
    id: ink
    objectName: "guideInk"
    required property var viewport
    required property bool editingCurve
    readonly property var guide: App.viewport.guideInk
    readonly property var camera: [viewport.cameraState, viewport.distance, width, height]
    visible: !viewport.comparisonBefore && !editingCurve && !!guide.points?.length
    onGuideChanged: requestPaint()
    onCameraChanged: requestPaint()
    onVisibleChanged: if (visible) requestPaint()

    function line(ctx, points) {
        let drawing = false
        ctx.beginPath()
        for (const point of points) {
            if (!point) { drawing = false; continue }
            if (drawing) ctx.lineTo(point.x, point.y)
            else ctx.moveTo(point.x, point.y)
            drawing = true
        }
    }
    function endpoint(ctx, point) {
        if (!point) return
        ctx.beginPath()
        ctx.arc(point.x, point.y, 3.7, 0, Math.PI * 2)
        ctx.fillStyle = Theme.guideInk
        ctx.fill()
        ctx.strokeStyle = Theme.canvas
        ctx.lineWidth = 1.5
        ctx.stroke()
    }
    function stroke(ctx, path) {
        const points = screenPoints
        line(ctx, points)
        ctx.strokeStyle = Theme.canvas
        ctx.lineWidth = 5.5
        ctx.stroke()
        ctx.strokeStyle = Theme.guideInk
        ctx.lineWidth = 3
        ctx.stroke()
        if (points.length) {
            endpoint(ctx, points[0])
            if (!path.closed) endpoint(ctx, points[points.length - 1])
        }
    }
    readonly property var screenPoints: {
        const state = camera
        return (guide.points || []).map(p => viewport.pointInFront(p) ? viewport.projectPoint(...p) : null)
    }
    readonly property var extent: {
        const points = screenPoints.filter(p => p && p.x >= 0 && p.x <= width && p.y >= 0 && p.y <= height)
        if (!points.length) return null
        const xs = points.map(p => p.x), ys = points.map(p => p.y)
        return {left: Math.min(...xs), right: Math.max(...xs), middle: (Math.min(...ys) + Math.max(...ys)) / 2}
    }
    Rectangle {
        id: caption
        visible: !!ink.extent && !ink.viewport.measuring
        x: !ink.extent ? 0 : ink.extent.right + width + 12 <= ink.width ? ink.extent.right + 10 : Math.max(4, ink.extent.left - width - 10)
        y: ink.extent ? Math.max(4, Math.min(ink.height - height - 4, ink.extent.middle - height / 2)) : 0
        width: Math.min(ink.width / 2, name.implicitWidth + 16); height: 23; radius: 4
        color: Theme.canvas; border.color: Theme.guideInk
        Label {
            id: name; anchors.fill: parent; anchors.leftMargin: 8; anchors.rightMargin: 8
            text: ink.guide.name ? (ink.guide.accepted ? "" : "Control points · ") + ink.guide.name : ""; color: Theme.guideInk; elide: Text.ElideRight; verticalAlignment: Text.AlignVCenter
        }
    }
    onPaint: {
        const ctx = getContext("2d")
        ctx.clearRect(0, 0, width, height)
        ctx.lineCap = "round"
        ctx.lineJoin = "round"
        if (guide.points?.length) stroke(ctx, guide)
    }
}
