import AnthroForge.Desktop 1.0
import QtQuick

Item {
    id: overlay
    required property var viewport
    readonly property var tool: App.tissuePainting
    anchors.fill: parent
    function direction(x,y,z) {
        const d=viewport.cameraDirection(x,y,z);
        return [d.x,-d.z,d.y];
    }
    function camera() {
        return viewport.cameraPosition().concat(direction(1,0,0),direction(0,1,0),
            direction(0,0,-1),[viewport.pixelsPerUnit(1),!viewport.orthographic]);
    }
    BrushCursor {
        id: brush
        objectName: "tissueBrushCursor"
        area: pointer
        diameter: pointer.enabled && !overlay.viewport.navigating ? overlay.tool.state.radius * 2 : 0
        ink: overlay.tool.state.through ? Theme.accent : Theme.handleColor
    }
    MouseArea {
        id: pointer; objectName: "tissuePaintPointer"
        anchors.fill: parent; enabled: overlay.tool.state.active && !viewport.keyboard.blocked
        visible: enabled
        acceptedButtons: Qt.LeftButton; hoverEnabled: true
        cursorShape: brush.diameter > 0 ? Qt.BlankCursor : Qt.ArrowCursor
        function update(mouse,press) {
            viewport.pointerPosition=Qt.point(mouse.x,mouse.y);
            overlay.tool.pointer([mouse.x-width/2,height/2-mouse.y],overlay.camera(),press);
        }
        onPressed: mouse => { viewport.forceActiveFocus(); update(mouse,true); }
        onPositionChanged: mouse => update(mouse,false)
        onReleased: mouse => { update(mouse,false); overlay.tool.release(); }
        onCanceled: overlay.tool.cancelStroke()
    }
    Connections {
        target: viewport
        function onCameraStateChanged() { if(overlay.tool.state.dragging) overlay.tool.cancelStroke(); }
        function onDistanceChanged() { if(overlay.tool.state.dragging) overlay.tool.cancelStroke(); }
    }
}
