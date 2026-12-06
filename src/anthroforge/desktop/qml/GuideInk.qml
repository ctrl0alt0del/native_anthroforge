import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls

Canvas {
    id: ink
    objectName: "guideInk"
    required property var viewport
    required property bool editingCurve
    readonly property var paths: App.viewport.guideInk
    readonly property var camera: [viewport.cameraState, viewport.distance, width, height]
    visible: !viewport.comparisonBefore
    onPathsChanged: requestPaint()
    onCameraChanged: requestPaint()
    onEditingCurveChanged: requestPaint()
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
        const points = path.points.map(p => viewport.pointInFront(p) ? viewport.projectPoint(...p) : null)
        line(ctx, points)
        ctx.strokeStyle = Theme.canvas
        ctx.lineWidth = path.focused ? 5.5 : 3.5
        ctx.stroke()
        ctx.strokeStyle = path.focused ? Theme.guideInk : Theme.curveColor
        ctx.lineWidth = path.focused ? 3 : 1.8
        ctx.stroke()
        if (path.focused && points.length) {
            endpoint(ctx, points[0])
            if (!path.closed) endpoint(ctx, points[points.length - 1])
        }
    }
    readonly property var firstGuide: paths.find(path => path.focused && path.points.length)
    readonly property var captionPoint: {
        const update = camera
        if (!firstGuide || !viewport.pointInFront(firstGuide.points[0])) return null
        return viewport.projectPoint(...firstGuide.points[0])
    }
    Rectangle {
        id: caption
        visible: !!ink.captionPoint && ink.viewport.highlightGuide && !ink.editingCurve && !ink.viewport.measuring &&
                 ink.captionPoint.x > 0 && ink.captionPoint.x < ink.width && ink.captionPoint.y > 0 && ink.captionPoint.y < ink.height
        x: ink.captionPoint ? Math.max(4, Math.min(ink.width - width - 4, ink.captionPoint.x + 9)) : 0
        y: ink.captionPoint ? Math.max(4, Math.min(ink.height - height - 4, ink.captionPoint.y - height / 2)) : 0
        width: Math.min(ink.width / 2, name.implicitWidth + 16); height: 23; radius: 4
        color: Theme.canvas; border.color: Theme.guideInk
        Label {
            id: name; anchors.fill: parent; anchors.leftMargin: 8; anchors.rightMargin: 8
            text: ink.firstGuide ? "Guide · " + ink.firstGuide.name : ""; color: Theme.guideInk; elide: Text.ElideRight; verticalAlignment: Text.AlignVCenter
        }
    }
    onPaint: {
        const ctx = getContext("2d")
        ctx.clearRect(0, 0, width, height)
        ctx.lineCap = "round"
        ctx.lineJoin = "round"
        for (const path of paths)
            if (!(path.focused && editingCurve) && (!path.focused || viewport.highlightGuide)) stroke(ctx, path)
    }
    Connections {
        target: ink.viewport
        function onHighlightGuideChanged() { ink.requestPaint() }
    }
}
