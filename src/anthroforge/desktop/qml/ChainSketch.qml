import QtQuick
import "ChainSketch.js" as Sketch

Rectangle {
    id: view
    objectName: "chainSketch"
    required property var editor
    readonly property var rows: editor.rows
    readonly property var bones: editor.bones
    readonly property var colors: ({base:Theme.canvas, label:Theme.text, selected:Theme.accent,
                                   fill:Theme.guideInk, bone:Theme.muted})
    readonly property var project: Sketch.bounds(rows, bones, width, height)
    readonly property var paths: rows.every(r => r.axis.length) ? rows.map(r => Sketch.path(r,project)) : []
    readonly property int pick: editor.pick
    color: Theme.canvas
    radius: Theme.radius
    clip: true
    onPathsChanged: canvas.requestPaint()
    onPickChanged: canvas.requestPaint()
    Canvas {
        id: canvas
        anchors.fill: parent
        onPaint: {
            const ctx = getContext("2d")
            ctx.clearRect(0,0,width,height)
            if (!view.paths.length) return
            Sketch.drawBones(ctx,view.rows,view.bones,view.paths,view.project,view.colors,view.pick)
            Sketch.landmarks(ctx,view.paths,view.rows,view.colors,view.pick)
        }
    }
    MouseArea {
        anchors.fill: parent
        property int active: -1
        onPressed: mouse => {
            active = view.paths.findIndex(p => Math.hypot(p.cut[0]-mouse.x,p.cut[1]-mouse.y)<14)
            if (active >= 0) view.editor.pick = active
            else {
                const hit = view.paths.findIndex(p => Math.hypot(p.tip[0]-mouse.x,p.tip[1]-mouse.y-10)<20)
                if (hit >= 0) view.editor.pick = hit
            }
        }
        onPositionChanged: mouse => {
            if (pressed && active >= 0)
                view.editor.depth(Sketch.nearest(view.paths[active].points,mouse.x,mouse.y))
        }
        onReleased: active = -1
        onCanceled: active = -1
    }
}
