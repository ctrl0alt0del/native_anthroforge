import QtQuick

Canvas {
    id: canvas
    required property var viewport
    readonly property var scene: viewport.scene
    readonly property var overlay: viewport.editor.overlay
    readonly property int trace: viewport.editor.pinned >= 0 ? viewport.editor.pinned : viewport.editor.trace
    readonly property var pose: [viewport.pitch,viewport.yaw,viewport.target,viewport.distance,width,height]
    onPoseChanged: requestPaint()
    onTraceChanged: requestPaint()
    onSceneChanged: requestPaint()
    onOverlayChanged: requestPaint()
    onVisibleChanged: if (visible) requestPaint()
    function line(ctx,row,color,width,head) {
        const points = row.map(p => viewport.project(...p))
        ctx.strokeStyle = color
        ctx.lineWidth = width
        ctx.beginPath()
        ctx.moveTo(points[0].x,points[0].y)
        for (const p of points.slice(1)) ctx.lineTo(p.x,p.y)
        if (head) arrow(ctx,points[0],points[1])
        ctx.stroke()
    }
    function arrow(ctx,a,b) {
        const angle = Math.atan2(b.y-a.y,b.x-a.x)
        for (const side of [-.55,.55]) {
            ctx.moveTo(b.x,b.y)
            ctx.lineTo(b.x-5*Math.cos(angle+side), b.y-5*Math.sin(angle+side))
        }
    }
    function pair(ctx,p,i) {
        if (trace >= 0 && trace !== i) return
        line(ctx,p[0],"#ffc388",4,false)
        line(ctx,p[1],"#76f5de",4,false)
        if (trace === i) line(ctx,[p[0][Math.floor(p[0].length/2)],p[1][Math.floor(p[1].length/2)]],"#ffffff",2,true)
    }
    onPaint: {
        const ctx = getContext("2d")
        ctx.reset()
        ctx.lineCap = "round"
        if (overlay[0]) for (const a of scene.arrows || []) line(ctx,a,"#e9fafb",1.35,true)
        if (overlay[2]) for (const d of scene.dividers || []) line(ctx,d,"#285f64",2,false)
        if (overlay[1]) (scene.spans || []).forEach((p,i) => pair(ctx,p,i))
    }
}
