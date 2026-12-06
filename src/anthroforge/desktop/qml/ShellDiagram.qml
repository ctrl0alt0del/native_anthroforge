import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Canvas {
    id: section
    required property real thickness
    required property real offset
    required property bool applied
    Layout.fillWidth: true; implicitHeight: 82
    Accessible.role: Accessible.Graphic
    Accessible.name: "Shell cross-section"
    Accessible.description: "The dashed line is the original surface. The band shows shell placement."
    ToolTip.visible: hover.hovered; ToolTip.text: Accessible.description; ToolTip.delay: 450
    HoverHandler { id: hover }
    onThicknessChanged: requestPaint()
    onOffsetChanged: requestPaint()
    onAppliedChanged: requestPaint()
    onVisibleChanged: if (visible) requestPaint()
    function forward(ctx, y) {
        ctx.bezierCurveTo(width*.29, y-19, width*.54, y+19, width*.78, y)
    }
    function band(ctx, top, bottom) {
        ctx.beginPath()
        ctx.moveTo(width*.09, top)
        forward(ctx, top)
        ctx.lineTo(width*.78, bottom)
        ctx.bezierCurveTo(width*.54, bottom+19, width*.29, bottom-19, width*.09, bottom)
        ctx.closePath()
        ctx.fillStyle = applied ? "#72573e" : Theme.header
        ctx.fill()
        ctx.strokeStyle = applied ? Theme.accent : Theme.muted
        ctx.stroke()
    }
    function measure(ctx, top, bottom) {
        const x = width*.85
        ctx.beginPath()
        ctx.moveTo(x, top); ctx.lineTo(x, bottom)
        ctx.moveTo(x-4, top); ctx.lineTo(x+4, top)
        ctx.moveTo(x-4, bottom); ctx.lineTo(x+4, bottom)
        ctx.stroke()
    }
    onPaint: {
        const ctx = getContext("2d")
        ctx.clearRect(0, 0, width, height)
        const span = Math.sign(thickness)*Math.min(26, 5+8*Math.log1p(60*Math.abs(thickness)))
        const y = height/2, top = y - span*(1+offset)/2, bottom = top + span
        ctx.lineWidth = 1.5
        band(ctx, top, bottom)
        measure(ctx, top, bottom)
        ctx.setLineDash([3,3]); ctx.strokeStyle = Theme.text
        ctx.beginPath(); ctx.moveTo(width*.04, y); ctx.lineTo(width*.09, y)
        forward(ctx, y); ctx.lineTo(width*.93, y); ctx.stroke(); ctx.setLineDash([])
    }
}
