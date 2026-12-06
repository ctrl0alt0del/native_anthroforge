import AnthroForge.Desktop 1.0
import QtQuick

Canvas {
    id: span
    required property var viewport
    required property var piece
    readonly property var camera: [viewport.cameraState, viewport.distance, width, height]
    readonly property var sections: {
        const revision = App.runtime.state.revision
        return visible && piece.id ? App.authoring.bodyGuideSpan(App.selection.selectedId, piece.id) : []
    }
    visible: !!piece.id && !piece.fit && !viewport.comparisonBefore && !App.runtime.state.hidden_categories.includes("curves")
    onSectionsChanged: requestPaint()
    onCameraChanged: requestPaint()
    function draw(ctx, points) {
        let penDown = false
        ctx.beginPath()
        for (const point of points) {
            if (!viewport.pointInFront(point)) { penDown = false; continue }
            const p = viewport.projectPoint(...point)
            if (penDown) ctx.lineTo(p.x, p.y)
            else ctx.moveTo(p.x, p.y)
            penDown = true
        }
        ctx.stroke()
    }
    onPaint: {
        const ctx = getContext("2d")
        ctx.clearRect(0, 0, width, height)
        ctx.strokeStyle = Theme.accent; ctx.lineWidth = 3; ctx.lineCap = "round"
        for (const segment of sections) draw(ctx, segment)
    }
}
