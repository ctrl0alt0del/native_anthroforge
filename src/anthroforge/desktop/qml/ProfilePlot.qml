import QtQuick
import QtQuick.Layouts

Canvas {
    id: plot
    required property var samples
    property var knots: []
    Layout.fillWidth: true
    Layout.preferredHeight: 64
    Accessible.role: Accessible.Graphic
    Accessible.name: qsTr("Profile preview")
    onSamplesChanged: requestPaint()
    onKnotsChanged: requestPaint()
    onVisibleChanged: if (visible) requestPaint()
    function bounds(data) {
        let left = data[0], right = left, low = 0, high = 0
        for (let i = 0; i + 1 < data.length; i += 2) {
            left = Math.min(left, data[i]); right = Math.max(right, data[i])
            low = Math.min(low, data[i + 1]); high = Math.max(high, data[i + 1])
        }
        return {left, low, dx: right - left || 1, dy: high - low || 1}
    }
    function trace(ctx, data, range, markers) {
        ctx.beginPath()
        for (let i = 0; i + 1 < data.length; i += 2) {
            const x = 6 + (width - 12) * (data[i] - range.left) / range.dx
            const y = height - 6 - (height - 12) * (data[i + 1] - range.low) / range.dy
            if (markers) { ctx.moveTo(x + 2.5, y); ctx.arc(x, y, 2.5, 0, 2 * Math.PI) }
            else if (i === 0) ctx.moveTo(x, y)
            else ctx.lineTo(x, y)
        }
        if (markers) ctx.fill()
        else ctx.stroke()
    }
    onPaint: {
        const ctx = getContext("2d")
        ctx.fillStyle = Theme.field
        ctx.fillRect(0, 0, width, height)
        if (!samples || !samples.length) return
        const range = bounds(Array.from(samples).concat(Array.from(knots || [])))
        ctx.strokeStyle = Theme.accent; ctx.fillStyle = Theme.text; ctx.lineWidth = 1.5
        trace(ctx, samples, range, false)
        trace(ctx, knots, range, true)
    }
}
