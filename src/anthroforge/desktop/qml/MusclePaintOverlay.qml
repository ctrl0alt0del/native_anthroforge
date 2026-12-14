import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls

Canvas {
    id: ink
    required property var state
    required property var viewport
    onStateChanged: requestPaint()
    onVisibleChanged: requestPaint()
    Connections {
        target: ink.viewport
        function onCameraTransformChanged() { ink.requestPaint() }
        function onOrthographicChanged() { ink.requestPaint() }
        function onDistanceChanged() { ink.requestPaint() }
    }
    function screen(p) { return viewport.projectPoint(p[0], p[1], p[2]) }
    onPaint: {
        const ctx = getContext("2d")
        ctx.clearRect(0,0,width,height)
        for (const row of state.findings || []) {
            if (!row.missed) continue
            const p = screen(row.position)
            ctx.strokeStyle = Theme.accent
            ctx.beginPath()
            ctx.arc(p.x,p.y,9,0,2*Math.PI)
            ctx.stroke()
        }
    }
    Repeater {
        model: ink.state.roots || []
        Button {
            id: root
            required property var modelData
            objectName: "muscleRoot_" + modelData.index + "_" + modelData.choice
            readonly property point projected: {
                // mapPositionFromScene requires the applied camera transform after navigation.
                const transform = ink.viewport.cameraTransform
                return ink.screen(modelData.position)
            }
            x: projected.x - width / 2; y: projected.y - height / 2
            width: 24
            height: 24
            padding: 0
            text: String(modelData.choice + 1)
            enabled: !ink.state.pending
            Accessible.name: "Root " + text + " for stroke " + (modelData.index + 1)
            Accessible.selected: modelData.selected
            ToolTip.visible: hovered || visualFocus
            ToolTip.text: Accessible.name
            ToolTip.delay: visualFocus ? 0 : 500
            onClicked: App.drawingTools.muscleAction("root", {index:modelData.index, choice:modelData.choice})
            contentItem: Label {
                text: root.text
                color: Theme.background
                horizontalAlignment: Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
            }
            background: Rectangle {
                anchors.centerIn: parent
                width: 18
                height: width
                radius: width / 2
                color: root.modelData.selected ? Theme.guideInk : Theme.curvePointColor
                border.color: root.visualFocus ? Theme.focus : Theme.background
                border.width: root.visualFocus || root.hovered ? 2 : 1
            }
        }
    }
}
