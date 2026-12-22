import AnthroForge.Desktop 1.0
import AnthroForge.Native 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick3D

Item {
    id: viewport
    required property var editor
    readonly property var scene: editor.service.sceneData
    property var target: [0, 0, 0]
    property real distance: 1
    property real pitch: -10
    property real yaw: 12
    property var layers: ["Reference", "Guide"]
    property var first: null
    property var picked: []
    property int handle: -1
    property int controlIndex: -1
    property real dx: 0
    property real dy: 0
    property real dz: 0
    readonly property string tool: editor.tool
    onToolChanged: Qt.callLater(resetPicks)
    function resetPicks() { picked = []; first = null; controlIndex = -1 }
    readonly property var opts: editor.opts
    readonly property string statusText: picked.length ? picked.length + " points selected" :
        first ? "Select the other side of the notch" :
        tool === "Lift" && handle >= 0 ? "Vertex " + handle + "   ·   " + dz.toFixed(1) + " mm" : ""
    clip: true
    function frame() {
        target = scene.center || [0,0,0]
        if (scene.angle !== undefined) yaw = scene.angle
        distance = Math.max(0.001, 1.55*(scene.size || 1))
    }
    function focusPage() {
        const i = editor.page
        layers = i < 2 ? ["Reference","Guide"] : i === 2 ? ["Footprint","Guide"] :
                 i === 3 ? ["Base","Reference"] : ["Tissue"]
        first = null
        handle = -1
    }
    function toggle(role) {
        layers = layers.includes(role) ? layers.filter(x => x !== role) : layers.concat(role)
    }
    function project(x, y, z) {
        const pt = cam.mapPositionFromScene(Qt.vector3d(x,z,-y))
        const f = height/(2*Math.max(cam.clipNear,-pt.z)*Math.tan(Math.PI/9))
        return Qt.point(width/2 + pt.x*f, height/2 - pt.y*f)
    }
    function hit(x,y,role) {
        for (const pick of view.pickAll(x,y)) {
            if (pick.objectHit.role !== role) continue
            const p = pick.scenePosition
            return [p.x,-p.z,p.y]
        }
        return null
    }
    function positionOnGuide(x,y) {
        const point = hit(x,y,"Guide")
        if (!point || opts.original) return
        if (tool === "Move") App.meshFit.run("mesh_fit.edit",{action:"move",point:point})
        else if (controlIndex >= 0)
            App.meshFit.run("mesh_fit.edit",{action:"control",index:controlIndex,point:point})
    }
    function paint(x,y) {
        if (tool === "Move" || tool === "Control") return positionOnGuide(x,y)
        if (tool === "Pair" || tool === "Divider") return mark(x,y)
        const close = tool === "Close"
        const point = hit(x,y,close ? "Footprint" : "Guide")
        if (!point) return
        let edit = {tool:tool.toLowerCase(), points:[point.map(x => x*1000)], radius:editor.radius}
        if (close) {
            const id = editor.service.nearest("Footprint",point)
            if (!first) { first = {id:id, point:edit.points[0]}; return }
            edit.ends = [first.id,id]
            edit.points.unshift(first.point)
            first = null
        }
        editor.service.change("strokes", (opts.strokes || []).concat([edit]))
        editor.service.run("footprint")
    }
    function mark(x,y) {
        const p = hit(x,y,"Tissue")
        if (!p) return
        const sheet = opts.directions || {pairs:[],mode:"Shared",dividers:[]}
        const list = picked.concat([editor.service.rim(p)])
        if (list.length < (tool === "Pair" ? 4 : 2)) { picked = list; return }
        const id = String(sheet.pairs.length+1)
        const row = {id:id,origin:list.slice(0,2),insertion:list.slice(2),group:id}
        const patch = tool === "Pair" ? {pairs:sheet.pairs.concat([row])} : {dividers:sheet.dividers.concat([list])}
        editor.service.change("directions",Object.assign({},sheet,patch))
        picked = []
        editor.service.run("customize")
    }
    function startLift(x,y) {
        const point = hit(x,y,"Base")
        if (!point) return
        handle = editor.service.nearest("Base",point)
        dx = dy = dz = 0
    }
    function lift() {
        if (handle < 0 || !(dx || dy || dz)) return
        const edit = {index:handle, radius:editor.radius, delta:[dx,dy,dz]}
        const list = opts.elevation?.handles || []
        editor.field("elevation","handles",list.concat([edit]))
        dx = dy = dz = 0
        editor.service.run("elevation")
    }
    function pan(dx,dy) {
        const f = 2*distance*Math.tan(Math.PI/9)/height
        const v = cam.mapDirectionToScene(Qt.vector3d(-dx*f, dy*f, 0))
        target = [target[0]+v.x,target[1]-v.z,target[2]+v.y]
    }
    Component.onCompleted: frame()
    property bool oriented: false
    onSceneChanged: if (scene.angle !== undefined && !oriented) { frame(); oriented = true }
    Shortcut { sequence: "F"; onActivated: viewport.frame() }
    View3D {
        id: view
        anchors.fill: parent
        camera: cam
        environment: SceneEnvironment {
            backgroundMode: SceneEnvironment.Color
            clearColor: Theme.canvas
            antialiasingMode: SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.High
        }
        Node {
            position: Qt.vector3d(viewport.target[0],viewport.target[2],-viewport.target[1])
            eulerRotation: Qt.vector3d(viewport.pitch,viewport.yaw,0)
            PerspectiveCamera { id: cam; z: viewport.distance; clipNear: z/1000; clipFar: z*100; fieldOfView: 40 }
            DirectionalLight { eulerRotation: Qt.vector3d(-35, -35, 0); brightness: 1.15 }
        }
        DirectionalLight { eulerRotation: Qt.vector3d(25, 155, 0); brightness: 0.7 }
        Node {
            eulerRotation.x: -90
            Repeater3D {
                model: viewport.scene.meshes || []
                delegate: Model {
                    required property var modelData
                    readonly property string role: modelData.role
                    visible: viewport.layers.includes(role)
                    pickable: visible
                    geometry: MeshGeometry { geometrySource: [modelData.handle, modelData.chunk, false] }
                    opacity: role === "Guide" ? .27 : role === "Reference" && viewport.editor.page >= 2 ? .38 : 1
                    materials: PrincipledMaterial {
                        baseColor: modelData.role === "Reference" ? "#d8cabc" : modelData.role === "Guide" ? "#96aec7" :
                                   modelData.role === "Base" ? "#b69fe0" : modelData.role === "Footprint" ? "#edb17e" : "#6bb9b2"
                        roughness: .68
                        cullMode: Material.NoCulling
                    }
                }
            }
        }
    }
    StudioArrows { anchors.fill: parent; viewport: viewport; visible: editor.page === 5 }
    MouseArea {
        anchors.fill: parent
        acceptedButtons: Qt.LeftButton | Qt.RightButton | Qt.MiddleButton
        property point last
        onPressed: event => {
            last = Qt.point(event.x,event.y)
            if (event.button !== Qt.LeftButton || editor.busy) return
            if (viewport.tool === "Lift") viewport.startLift(event.x,event.y)
            else if (viewport.tool !== "Orbit") viewport.paint(event.x,event.y)
        }
        onPositionChanged: event => {
            const x = event.x-last.x, y = event.y-last.y
            if (pressedButtons & (Qt.RightButton | Qt.MiddleButton)) viewport.pan(x,y)
            else if (viewport.tool === "Orbit") {
                viewport.yaw -= x*.35
                viewport.pitch = Math.min(89,Math.max(-89,viewport.pitch-y*.35))
            } else if (editor.unlocked && viewport.tool === "Lift") {
                viewport.dx += x*viewport.distance*700/height
                viewport.dy -= y*viewport.distance*700/height
            }
            last = Qt.point(event.x,event.y)
        }
        onReleased: if (viewport.tool === "Lift" && !editor.busy) viewport.lift()
        onWheel: event => {
            if (viewport.tool === "Lift" && viewport.handle >= 0 && !editor.busy) {
                viewport.dz += event.angleDelta.y/240
                wheelDelay.restart()
            } else viewport.distance = Math.max(.0001,viewport.distance*Math.exp(-event.angleDelta.y*.001))
        }
    }
    Timer { id: wheelDelay; interval: 220; onTriggered: viewport.lift() }
    Repeater {
        model: editor.page === 1 && viewport.tool === "Control" ? (viewport.scene.nodes || []) : []
        RoundButton {
            required property int index
            required property var modelData
            readonly property point location: {
                const refresh = viewport.yaw + viewport.pitch + viewport.distance + viewport.target[0]
                return viewport.project(modelData[0],modelData[1],modelData[2])
            }
            x: location.x - width/2
            y: location.y - height/2
            width: 26
            height: 26
            text: index+1
            Accessible.name: "Move control " + text
            highlighted: viewport.controlIndex === index
            onClicked: viewport.controlIndex = index
        }
    }
    Column {
        anchors { top: parent.top; left: parent.left; margins: Theme.sectionGap }
        spacing: Theme.compactGap
        Label { text: editor.mesh.labelTarget || ""; color: Theme.muted }
        Label { text: editor.mesh.name || ""; font.pixelSize: 17; font.weight: Font.DemiBold; color: Theme.text }
        Label {
            color: Theme.accent
            text: viewport.statusText
        }
        Label { color: Theme.accent; visible: !!viewport.editor.busy; text: "Calculating…" }
    }
    UiButton {
        anchors { top: parent.top; right: parent.right; margins: Theme.inset }
        text: "Fit view"; hint: "Frame the mesh (F)"; onClicked: viewport.frame()
    }
    RowLayout {
        anchors { bottom: parent.bottom; horizontalCenter: parent.horizontalCenter; bottomMargin: Theme.inset }
        spacing: Theme.compactGap
        Repeater {
            model: ["Reference","Guide","Footprint","Base","Tissue"]
            UiButton {
                required property string modelData
                text: modelData
                checked: viewport.layers.includes(modelData)
                enabled: (viewport.scene.meshes || []).some(m => m.role === modelData)
                onClicked: viewport.toggle(modelData)
            }
        }
    }
}
