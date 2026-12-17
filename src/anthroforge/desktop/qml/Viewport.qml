import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick3D
import QtQuick3D.Helpers
import AnthroForge.Native 1.0

Item {
    id: viewport
    clip: true
    signal importRequested()
    signal openRequested()
    signal createRequested()
    signal rulerRequested()
    property bool insertPointTool: false
    property bool toolSwitchPending: false
    property bool fittingEnabled: false
    readonly property bool preciseDepth: App.drawingTools.state.guide_active ||
        (fittingEnabled && App.meshFit.state.active) || App.viewport.meshModel.hasMembraneParent
    readonly property string transformGesture: modalTransforming ? modalTransform.gesture.mode : gizmo.dragging ? gizmo.drag.mode : ""
    readonly property string transformPrompt: {
        const target = App.selection.selectedData.name || "Selection";
        if (!gizmo.dragging) return target + " · Click or press Enter to apply. Esc cancels.";
        const axis = gizmo.drag.hit.axis;
        return target + (axis >= 0 && axis < 3 ? " · " + ["X","Y","Z"][axis] + " axis" : "") + " · Release to apply. Esc cancels.";
    }
    readonly property string guidePrompt: App.drawingTools.state.guide_active ? guideInstruction() : ""
    function guideInstruction() {
        const drawing = App.drawingTools.state, guide = App.skinPanel.state.guides;
        const layer = guide?.checkpoints?.find(row => row.id === guide.active);
        const name = layer ? layer.label : "Choose a drawing checkpoint";
        if (drawing.guide_message || drawing.guide?.error) return name + " · " + (drawing.guide_message || drawing.guide.error);
        if (drawing.membrane?.review?.away) return "Return to the Membrane to finish direction review."
        if (drawing.membrane?.review?.ready) return "Pick a start or segment on the sheet, then review in the inspector."
        if (drawing.editing_membrane) return membranePrompt(drawing.membrane.action)
        if (drawing.guide_pending) return name + " · Preparing patch preview…";
        if (drawing.guide?.ready) return name + " · Preview ready. Create Membrane or cancel.";
        if (drawing.choosing_interior) return name + " · Click inside the boundary."
        return name + (drawing.boundary_ready ? " · Select the target tool, then click inside the boundary." : " · Click to place corners or drag to draw a closed boundary.");
    }
    function membranePrompt(action) {
        const prompts = {Arrow:"Drag from a shaft to branch or start a new arrow.",
            Redraw:"Drag between two handles in loop order.", Hole:"Draw around the opening.",
            "Remove hole":"Pick the edge of an opening.", Reverse:"Pick the arrow to reverse.",
            Grab:"Drag a handle. Adjust falloff in settings.", "Move node":"Drag a direction point.",
            Thickness:"Paint a correction on this Tissue.", "Erase thickness":"Brush to restore the profile.",
            "Add pin":"Click inside the membrane. Adjust lift and spread in Inflation.",
            "Move pin":"Drag a numbered pin.", "Remove pin":"Click a numbered pin to remove it.",
            "Delete arrow":"Pick the arrow to remove.", "Remove branch":"Pick the branch to remove.",
            Insert:"Click on the outline to insert a point.", Delete:"Pick a handle to remove.", Smooth:"Pick a corner to smooth."}
        return prompts[action] || "Brush along the outline."
    }
    function openInspection(page) { inspectionTools.show(page); }
    property var keyboard: inactiveInput
    QtObject {
        id: inactiveInput
        readonly property bool blocked: true
        readonly property int modifiers: 0
        function held(action) { return false; }
        function matches(action, mask) { return false; }
        function shortcut(command) { return ""; }
    }
    readonly property bool comparisonBefore: App.shortcutComparison.before
    readonly property bool sceneCurves: !App.runtime.state.hidden_categories.includes("curves")
    function toggleSceneCurves() {
        const hidden = App.runtime.state.hidden_categories.filter(k => k !== "curves")
        if (sceneCurves) hidden.push("curves")
        App.runtime.run("workspace.update", {hidden_categories: hidden})
    }
    property bool gridVisible: true
    property bool xray: false
    property string viewName: "User view"
    property string toolMode: "Move"
    ViewSnapshot { id: shortcutEffects; source: App.shortcutPanel.editing.inspectionView }
    property bool orthographic: false
    readonly property vector3d imageViewAxis: Qt.vector3d(view.camera.forward.x, -view.camera.forward.z, view.camera.forward.y)
    readonly property string imageAlignmentAxis: !orthographic ? "" : Math.abs(imageViewAxis.x)>0.999999 ? "X" : Math.abs(imageViewAxis.y)>0.999999 ? "Y" : Math.abs(imageViewAxis.z)>0.999999 ? "Z" : ""
    onImageViewAxisChanged: App.viewport.setViewportDirection([imageViewAxis.x,imageViewAxis.y,imageViewAxis.z])
    property real distance: 4
    property int depthIndex: 0
    property point pointerPosition: Qt.point(-1, -1)
    property point previousPointer: Qt.point(-2, -2)
    property bool cameraDirty: true
    property bool restoringCamera: false
    property var preservedCamera: null
    readonly property bool canRestoreView: preservedCamera !== null
    readonly property bool drawing: App.drawingTools.state.active
    readonly property bool measuring: drawing || App.inspectionTools.state.active || App.imageTools.state.active || App.tissueInspection.state.active || App.tissuePainting.state.active || App.placementInspection.state.active
    readonly property var selected: App.graphDisplay.active ? App.graphDisplay.transformData : App.authoring.transformData
    readonly property bool transformAvailable: !comparisonBefore && !!selected.id && !!selected.transformable && !selected.readonly && !App.runtime.state.waiting
    readonly property bool modalTransforming: modalTransform.active
    readonly property bool transforming: gizmo.dragging || curveEditor.dragging || modalTransforming || App.drawingTools.state.painting || App.tissuePainting.state.dragging
    readonly property bool snapping: keyboard.held("snapSurface") && App.authoring.active &&
        (curveEditor.dragging || (gizmo.dragging && toolMode==="Move") || (modalTransforming && modalTransform.gesture.mode==="Move"))
    readonly property bool insertionPreview: curveEditor.previewActive
    readonly property bool navigating: !!(navigation.pressedButtons & (Qt.MiddleButton | Qt.RightButton))
    readonly property matrix4x4 cameraTransform: view.camera.sceneTransform
    readonly property var cameraState: [cameraOrigin.x,cameraOrigin.y,cameraOrigin.z,cameraOrigin.eulerRotation.x,cameraOrigin.eulerRotation.y,cameraOrigin.eulerRotation.z,orthographic]
    readonly property real gizmoSize: distance * 1.1 * 90 / Math.max(1,height)
    readonly property real perspectiveExtent: perspectiveCamera.fieldOfViewOrientation === PerspectiveCamera.Horizontal ? width : height
    readonly property real perspectivePixels: Math.max(1, perspectiveExtent) / (2 * Math.tan(perspectiveCamera.fieldOfView * Math.PI / 360))

    function inspectScene(): string {
        let vertices = 0, finite = true;
        for (let i=0;i<meshRepeater.count;i++) {
            const node=meshRepeater.objectAt(i), model=node.meshNode, p=model.scenePosition;
            vertices += model.geometry.vertexCount;
            finite = finite && isFinite(p.x) && isFinite(p.y) && isFinite(p.z);
        }
        const p=gizmo.probe(0);
        const c=cameraOrigin.position, r=cameraOrigin.eulerRotation;
        return JSON.stringify({chunks:meshRepeater.count,vertices:vertices,finite:finite,gizmo:[p.x,p.y],handle:gizmo.visible,
            camera:[c.x,-c.z,c.y,r.x,r.y,r.z,distance],orthographic:orthographic,selected:App.selection.selectedId});
    }

    function cameraPoint(x,y,depth) {
        if(orthographic) return Qt.vector3d((x-width/2)/orthoCamera.horizontalMagnification,(height/2-y)/orthoCamera.verticalMagnification,-depth);
        const factor=depth/perspectivePixels;
        return Qt.vector3d((x-width/2)*factor,(height/2-y)*factor,-depth);
    }
    function worldRay(x,y) {
        const camera=view.camera;
        const a=camera.mapPositionToScene(cameraPoint(x,y,camera.clipNear));
        const local=orthographic?Qt.vector3d(0,0,-1):cameraPoint(x,y,1);
        const d=camera.mapDirectionToScene(local);
        return {origin:[a.x,-a.z,a.y],direction:[d.x,-d.z,d.y]};
    }
    function cameraPosition() {
        const p=view.camera.mapPositionToScene(Qt.vector3d(0,0,0));
        return [p.x,-p.z,p.y];
    }
    function cameraDirection(x,y,z) { return view.camera.mapDirectionToScene(Qt.vector3d(x,y,z)); }
    function rayAt(x, y, select, extend) {
        if(comparisonBefore || drawing || App.tissuePainting.state.active) return {};
        const ray=worldRay(x,y), origin=ray.origin, direction=ray.direction;
        if(App.placementInspection.state.active) { App.placementInspection.probe(origin,direction,select); return {}; }
        if(App.tissueInspection.state.active) { App.tissueInspection.probe(origin,direction,select); return {}; }
        if(App.imageTools.state.active) { App.imageTools.probe(origin,direction,select); return {}; }
        if(measuring) { App.inspectionTools.probe(origin,direction,depthIndex,select); return {}; }
        if(App.graphDisplay.shownIds.length && graphOverlay.pick(ray, select)) return {};
        if(App.authoring.visible) {
            if(App.authoring.pick(origin,direction,distance*.012,depthIndex,select,!!extend,!curveEditor.visible || depthIndex>0) || App.authoring.state.editing) return {};
        }
        return App.selection.pick(origin, direction, depthIndex, select, distance*.012, !!extend);
    }
    function screenPoint(axis) {
        if (!selected.id) return Qt.point(-100, -100);
        const p = selected.trs;
        const x = p[0] + (axis === 0 ? gizmoSize : 0);
        const y = p[1] + (axis === 1 ? gizmoSize : 0);
        const z = p[2] + (axis === 2 ? gizmoSize : 0);
        return projectPoint(x,y,z);
    }
    function projectPoint(x: real,y: real,z: real): point {
        const p=view.camera.mapPositionFromScene(Qt.vector3d(x,z,-y));
        const magnification=pixelsPerUnit(-p.z);
        return Qt.point(width/2+p.x*magnification,height/2-p.y*magnification);
    }
    function pointInFront(point) {
        return view.camera.mapPositionFromScene(Qt.vector3d(point[0],point[2],-point[1])).z < -view.camera.clipNear;
    }
    function formatLength(value) { return (value/App.runtime.state.unit_factor).toFixed(3)+" "+App.runtime.state.display_units; }
    function brushPixels(diameter, hit) {
        // The camera target plane gives an estimate when the pointer misses the guide.
        if (orthographic || hit.length !== 3) return diameter * pixelsPerUnit(distance)
        const position = Qt.vector3d(hit[0], hit[2], -hit[1])
        return diameter * pixelsPerUnit(-view.camera.mapPositionFromScene(position).z)
    }
    function pixelsPerUnit(depth) {
        if(orthographic) return orthoCamera.verticalMagnification;
        return perspectivePixels / Math.max(perspectiveCamera.clipNear, depth);
    }
    function cancelTransform() { modalTransform.finish(true); curveEditor.finish(true); gizmo.cancel(); App.viewport.endTransform(true); }
    function confirmTransform() { if(drawing) App.drawingTools.finish(); else if(modalTransforming) modalTransform.finish(false); }
    function startModalTransform(mode) { if(!measuring) modalTransform.begin(mode); }
    function applyBookmark(values, orthographic, name) {
        if(!canRestoreView) preservedCamera=captureCamera();
        App.viewport.rebaseTransform();
        cameraOrigin.position=Qt.vector3d(values[0],values[2],-values[1]);
        cameraOrigin.eulerRotation=Qt.vector3d(values[3],values[4],values[5]);
        distance=values[6]; viewport.orthographic=orthographic; viewName=name;
        finishCameraChange();
    }
    function updateTransform() { curveEditor.updateDrag(); gizmo.updateDrag(pointerPosition); modalTransform.update(); }
    function surfaceOffset(steps) {
        const p=selected.trs, local=view.camera.mapPositionFromScene(Qt.vector3d(p[0],p[2],-p[1]));
        const step=8/pixelsPerUnit(-local.z)*(keyboard.held("precision") ? .1 : 1);
        App.authoring.curveInteraction.adjustOffset(steps*step); updateTransform();
    }
    function resetSurfaceOffset() { App.authoring.curveInteraction.resetOffset(); updateTransform(); }
    function screenTranslation(delta) {
        return screenTranslationAt(delta,selected.trs);
    }
    function screenTranslationAt(delta,pivot) {
        const camera=view.camera, local=camera.mapPositionFromScene(Qt.vector3d(pivot[0],pivot[2],-pivot[1]));
        const depth=Math.max(camera.clipNear,-local.z);
        const offset=cameraPoint(width/2+delta.x,height/2+delta.y,depth).minus(cameraPoint(width/2,height/2,depth));
        const d=camera.mapDirectionToScene(offset);
        return [d.x,-d.z,d.y];
    }
    function pan(dx, dy) {
        const camera = orthographic ? orthoCamera : perspectiveCamera;
        const shift = camera.mapDirectionToScene(Qt.vector3d(-dx*distance/height, dy*distance/height, 0));
        cameraOrigin.position = cameraOrigin.position.plus(shift);
    }
    function storeCamera() {
        if (restoringCamera) return;
        const p=cameraOrigin.position, r=cameraOrigin.eulerRotation;
        App.viewport.saveCamera([p.x,-p.z,p.y,r.x,r.y,r.z,distance],orthographic);
    }
    function setView(name) {
        const rotations = {Front:[0,0,0], Right:[0,90,0], Top:[-90,0,0]};
        const angles = rotations[name], center=App.viewport.selectionCenter();
        if(!angles) return;
        if(!canRestoreView) preservedCamera=captureCamera();
        App.viewport.rebaseTransform();
        centerView(center);
        cameraOrigin.eulerRotation = Qt.vector3d(angles[0],angles[1],angles[2]);
        orthographic = true; viewName = name;
        finishCameraChange();
    }
    function captureCamera() {
        const p=cameraOrigin.position, r=cameraOrigin.eulerRotation;
        return {position:[p.x,p.y,p.z],rotation:[r.x,r.y,r.z],
            distance:distance,orthographic:orthographic,name:viewName};
    }
    function restoreView() {
        if(!canRestoreView) return;
        const saved=preservedCamera, p=saved.position, r=saved.rotation;
        App.viewport.rebaseTransform();
        cameraOrigin.position=Qt.vector3d(p[0],p[1],p[2]);
        cameraOrigin.eulerRotation=Qt.vector3d(r[0],r[1],r[2]);
        distance=saved.distance;
        orthographic=saved.orthographic;
        viewName=saved.name;
        preservedCamera=null;
        finishCameraChange();
    }
    function finishCameraChange() {
        curveEditor.rebase();
        gizmo.rebase();
        modalTransform.rebase();
        cameraDirty=true;
        cameraSave.restart();
    }
    function centerView(center) {
        if(!center.length) return;
        const position=Qt.vector3d(center[0],center[2],-center[1]);
        const depth=-view.camera.mapPositionFromScene(position).z;
        if(!orthographic) distance=height/(pixelsPerUnit(depth)*1.1);
        cameraOrigin.position=position;
    }
    function refreshOverlays() {
        anchorMarkers.requestPaint();
        measurementOverlay.requestPaint();
    }
    onOrthographicChanged: { App.viewport.setViewportProjection(orthographic); cameraSave.restart(); }

    Rectangle { anchors.fill: parent; color: Theme.canvas }
    ImageLayer {
        id: backImages; anchors.fill: parent; sourceCamera: view.camera; orthographic: viewport.orthographic; viewAxis: viewport.imageViewAxis
        depthLayer: "BACK"
    }
    View3D {
        id: view
        anchors.fill: parent
        camera: viewport.orthographic ? orthoCamera : perspectiveCamera
        environment: SceneEnvironment {
            backgroundMode: SceneEnvironment.Transparent
            antialiasingMode: SceneEnvironment.MSAA
            antialiasingQuality: SceneEnvironment.High
        }
        Node {
            id: cameraOrigin
            eulerRotation: Qt.vector3d(-18, 25, 0)
            PerspectiveCamera {
                id: perspectiveCamera
                z: viewport.distance
                clipNear: Math.max(0.00001, viewport.distance / (viewport.preciseDepth ? 100 : 10000))
                clipFar: Math.max(1000, viewport.distance*100)
            }
            OrthographicCamera {
                id: orthoCamera
                z: viewport.distance
                clipNear: perspectiveCamera.clipNear
                clipFar: perspectiveCamera.clipFar
                horizontalMagnification: viewport.height/(viewport.distance*1.1)
                verticalMagnification: horizontalMagnification
            }
            // Camera-relative studio lights keep form readable throughout an orbit.
            DirectionalLight { eulerRotation: Qt.vector3d(-35,-35,0); brightness: 1.05; ambientColor: "#262930" }
            DirectionalLight { eulerRotation: Qt.vector3d(20,50,0); brightness: .3 }
            DirectionalLight { eulerRotation: Qt.vector3d(-20,160,0); brightness: .4 }
        }
        Model {
            visible: viewport.gridVisible
            eulerRotation.x: -90
            geometry: GridGeometry { horizontalLines: 41; verticalLines: 41; horizontalStep: .25; verticalStep: .25 }
            materials: DefaultMaterial { lighting: DefaultMaterial.NoLighting; diffuseColor: Theme.divider; cullMode: Material.NoCulling }
            opacity: .22
        }
        PathScene { effects: shortcutEffects.data }
        FiberDisplayScene { effects: shortcutEffects.data }
        Node {
            id: worldScene
            eulerRotation.x: -90
            ShortcutComparisonScene {}
            MembraneScene { state: App.drawingTools.state.membrane || ({}) }
            Repeater3D {
                model: App.shortcutComparison.state.points || []
                Model {
                    required property var modelData
                    position: Qt.vector3d(modelData.position[0],modelData.position[1],modelData.position[2])
                    source: "#Sphere"; scale: Qt.vector3d(viewport.gizmoSize*.0012,viewport.gizmoSize*.0012,viewport.gizmoSize*.0012)
                    pickable: false
                    materials: DefaultMaterial { diffuseColor: "#74d9df"; lighting: DefaultMaterial.NoLighting }
                }
            }
            TissueInspectionScene { distance: viewport.distance; visible: !viewport.comparisonBefore }
            MeasurementAxes { distance: viewport.distance; visible: !viewport.comparisonBefore }
            PlacementInspectionScene { distance: viewport.distance; visible: !viewport.comparisonBefore }
            InspectionScene { distance: viewport.distance; geometryModel: App.spatialEvidence.geometry; evidenceSource: App.spatialEvidence; sections: false; primaryOpacity: .25; visible: !viewport.comparisonBefore }
            TissueInspectionScene { distance: viewport.distance; geometryModel: App.tissuePainting.geometry; annotations: false; visible: !viewport.comparisonBefore }
            RouteInspectionScene { distance: viewport.distance }
            PointScene { markerScale: viewport.gizmoSize * 0.0012 }
            ImageScene { layer: "NORMAL"; orthographic: viewport.orthographic; viewAxis: viewport.imageViewAxis }
            ImageScene { historical: true; layer: "NORMAL"; orthographic: viewport.orthographic; viewAxis: viewport.imageViewAxis }
            Repeater3D {
                id: meshRepeater
                model: App.viewport.meshModel
                delegate: Node {
                    required property var item
                    property alias meshNode: meshNode
                    position: Qt.vector3d(item.trs[0], item.trs[1], item.trs[2])
                    rotation: Qt.quaternion(item.quaternion[0], item.quaternion[1], item.quaternion[2], item.quaternion[3])
                    scale: Qt.vector3d(item.trs[6], item.trs[7], item.trs[8])
                    Model {
                        id: meshNode
                        objectName: "surface_" + item.id + "_" + item.chunk
                        visible: !viewport.comparisonBefore && item.active && !(App.tissueInspection.state.hiddenOwners || []).includes(item.id) && App.tissuePainting.state.hiddenOwner !== item.id
                        // Shift only the world-space guide along each eye ray. Preserve its silhouette.
                        readonly property bool backing: !!item.membrane_parent || item.id.startsWith("drawing-guide:")
                        readonly property real depthScale: backing && !viewport.orthographic ? 1.00015 : 1
                        scale: Qt.vector3d(depthScale, depthScale, depthScale)
                        position: {
                            const p = item.geometry_offset
                            const offset = Qt.vector3d(p[0], p[1], p[2])
                            if (!backing) return offset
                            if (!viewport.orthographic)
                                return offset.plus(worldScene.mapPositionFromScene(view.camera.scenePosition).times(1 - depthScale))
                            // Four depth-buffer steps at the orthographic far plane.
                            const bias = 4 * (orthoCamera.clipFar - orthoCamera.clipNear) / 16777216
                            return offset.plus(worldScene.mapDirectionFromScene(orthoCamera.forward).times(bias))
                        }
                        geometry: MeshGeometry { assetId: item.handle; chunk: item.chunk; reflected: item.trs[6]*item.trs[7]*item.trs[8] < 0 }
                        readonly property bool ribbon: item.id.startsWith("muscle-paint:") || item.id.startsWith("fit-outline:")
                        readonly property bool fitMesh: item.id.startsWith("fit-source:")
                        opacity: ribbon ? item.opacity : item.context_dimmed ? .08 : App.shortcutComparison.state.mode === "Overlay" ? .65 : App.authoring.state.editing && item.id === App.selection.selectedId && ["LOFT","BODY"].indexOf(App.authoring.state.primitive?.kind) >= 0 ? .35 : !viewport.xray ? 1 : item.id === App.selection.selectedId ? .65 : item.id === App.selection.hoveredId ? .5 : .3
                        property Material normalMaterial: PrincipledMaterial {
                            baseColor: item.color
                            alphaMode: meshNode.fitMesh && item.opacity < 1 ? PrincipledMaterial.Blend : PrincipledMaterial.Opaque
                            opacity: meshNode.fitMesh ? item.opacity : 1
                            roughness: .65
                            specularAmount: .25
                            cullMode: Material.NoCulling
                            emissiveFactor: item.id === App.selection.selectedId ? Qt.vector3d(.015,.015,.015) :
                                            item.id === App.selection.hoveredId ? Qt.vector3d(.035,.035,.035) : Qt.vector3d(0,0,0)
                        }
                        property Material ribbonMaterial: DefaultMaterial {
                            diffuseColor: item.color
                            lighting: DefaultMaterial.NoLighting
                            cullMode: Material.NoCulling
                        }
                        property Material clippedMaterial: SectionMaterial { tint: item.color }
                        materials: App.sectionTools.state.enabled && App.sectionTools.state.cut && (App.sectionTools.state.wholeScene || App.sectionTools.state.target===item.id) ? clippedMaterial : ribbon ? ribbonMaterial : normalMaterial
                    }
                    Node {
                        parent: selectionOutline.sceneRoot
                        position: Qt.vector3d(item.trs[0],item.trs[1],item.trs[2])
                        rotation: Qt.quaternion(item.quaternion[0],item.quaternion[1],item.quaternion[2],item.quaternion[3])
                        scale: Qt.vector3d(item.trs[6],item.trs[7],item.trs[8])
                        Model {
                            objectName: "mask_" + item.key
                            visible: !viewport.comparisonBefore && item.active && !(App.tissueInspection.state.hiddenOwners || []).includes(item.id) && App.tissuePainting.state.hiddenOwner !== item.id && (item.id === App.selection.selectedId || (!viewport.xray && !item.context_dimmed))
                            position: meshNode.position
                            scale: meshNode.scale
                            // Each View3D owns its Qt geometry lifetime; both read the same native result.
                            // Sharing meshNode.geometry crashed after delete/recreate in Qt 6.12.
                            geometry: MeshGeometry { assetId: item.handle; chunk: item.chunk; reflected: item.trs[6]*item.trs[7]*item.trs[8] < 0 }
                            property Material normalMaterial: DefaultMaterial { lighting: DefaultMaterial.NoLighting; diffuseColor: item.id === App.selection.selectedId ? "white" : "black"; cullMode: Material.NoCulling }
                            property Material clippedMaterial: SectionMaterial { tint: item.id === App.selection.selectedId ? "white" : "black"; unlit: true }
                            materials: App.sectionTools.state.enabled && App.sectionTools.state.cut && (App.sectionTools.state.wholeScene || App.sectionTools.state.target===item.id) ? clippedMaterial : normalMaterial
                        }
                    }
                    ResourceLoader { geometries: [meshNode.geometry] }
                }
            }
            Repeater3D {
                model: App.viewport.markerModel
                delegate: Model {
                    required property var item
                    visible: !item.asset && item.visible
                    position: Qt.vector3d(item.trs[0],item.trs[1],item.trs[2])
                    source: "#Sphere"
                    scale: Qt.vector3d(.0003,.0003,.0003)
                    opacity: item.opacity
                    materials: PrincipledMaterial { baseColor: "#d7bf78" }
                }
            }
        }
    }
    ImageLayer {
        id: frontImages; anchors.fill: parent; sourceCamera: view.camera; orthographic: viewport.orthographic; viewAxis: viewport.imageViewAxis
        depthLayer: "FRONT"
    }
    SelectionOutline {
        id: selectionOutline; objectName: "selectionOutline"; anchors.fill: parent
        sourceCamera: view.camera; orthographic: viewport.orthographic
        visible: !viewport.comparisonBefore && !!App.selection.selectedData.asset && !!App.selection.selectedData.surface_visible
    }
    AuthoringView {
        visible: !viewport.comparisonBefore
        anchors.fill: parent; sourceCamera: view.camera
        orthographic: viewport.orthographic; distance: viewport.distance
        projectCurves: curveEditor.visible
    }
    GraphOverlay {
        id: graphOverlay
        objectName: "graphDisplayView"
        readonly property var graph: App.graphDisplay.scene
        anchors.fill: parent
        visible: !viewport.comparisonBefore && App.graphDisplay.shownIds.length > 0
        camera: view.camera
        orthographic: viewport.orthographic
        pixelsAtUnitDepth: orthographic ? orthoCamera.verticalMagnification : viewport.perspectivePixels
        lines: ({branches: graph.lines})
        points: graph
        function pick(ray, select) {
            const origin = orthographic ? ray.origin : viewport.cameraPosition();
            return App.graphDisplay.pick(origin, ray.direction, 9 / pixelsAtUnitDepth, select, !orthographic);
        }
    }
    SelectionOutline {
        id: shortcutOutline; objectName: "shortcutEffectsOutline"; anchors.fill: parent
        sourceCamera: view.camera; orthographic: viewport.orthographic; useMaskColors: 1
        visible: !!shortcutEffects.data.shown
        content: Component { ShortcutEffectMeshes { effects: shortcutEffects.data } }
    }
    MouseArea {
        id: navigation
        anchors.fill: parent
        hoverEnabled: true
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton | Qt.RightButton
        property point previous: Qt.point(0,0)
        onPressed: function(mouse) {
            viewport.forceActiveFocus();
            previous = Qt.point(mouse.x,mouse.y);
            if (mouse.button !== Qt.LeftButton) return;
            viewport.depthIndex = keyboard.matches("deeperSelection",mouse.modifiers) ? viewport.depthIndex + 1 : 0;
            viewport.rayAt(mouse.x,mouse.y,true,keyboard.matches("extendSelection",mouse.modifiers));
        }
        onPositionChanged: function(mouse) {
            viewport.pointerPosition = Qt.point(mouse.x,mouse.y);
            if (!(pressedButtons & (Qt.MiddleButton | Qt.RightButton))) return;
            const dx = mouse.x-previous.x, dy = mouse.y-previous.y;
            if (keyboard.matches("pan",mouse.modifiers)) viewport.pan(dx,dy);
            else { cameraOrigin.eulerRotation = Qt.vector3d(cameraOrigin.eulerRotation.x-dy*.35,cameraOrigin.eulerRotation.y-dx*.35,0); viewport.viewName = "User view"; }
            previous = Qt.point(mouse.x,mouse.y);
            viewport.cameraDirty = true;
            cameraSave.restart();
        }
        onWheel: function(wheel) {
            viewport.distance = Math.max(.002, Math.min(100000, viewport.distance*Math.exp(-wheel.angleDelta.y/1000)));
            viewport.cameraDirty = true;
            cameraSave.restart();
        }
        onDoubleClicked: { if(!viewport.measuring) App.viewport.frameSelection(); }
    }
    TransformGizmo { id: gizmo; objectName: "transformGizmo"; anchors.fill: parent; viewport: viewport; enabled: !viewport.measuring && !viewport.comparisonBefore }
    GuideInk { anchors.fill: parent; viewport: viewport; editingCurve: curveEditor.visible }
    MeshFitOverlay {
        anchors.fill: parent; viewport: viewport
        visible: viewport.fittingEnabled && !viewport.drawing && !viewport.comparisonBefore
    }
    CurveEditOverlay { id: curveHandles; anchors.fill: parent; viewport: viewport; visible: curveEditor.visible }
    CurveEditor { id: curveEditor; objectName: "curveEditor"; anchors.fill: parent; viewport: viewport; handleOverlay: curveHandles; keyboard: viewport.keyboard; enabled: !viewport.measuring && !viewport.comparisonBefore }
    CurveFeedback { anchors.fill: parent; viewport: viewport }
    ModalTransform { id: modalTransform; objectName: "modalTransform"; anchors.fill: parent; viewport: viewport }
    MeasurementOverlay { id: measurementOverlay; viewport: viewport }
    TissueInspectionOverlay { viewport: viewport }
    MeasurementLabels { anchors.fill:parent; viewport:viewport; visible:!viewport.comparisonBefore }
    ImageCalibrationOverlay { viewport: viewport }
    DrawingOverlay { viewport: viewport }
    TissuePaintingOverlay { viewport: viewport }
    InspectionTools { id: inspectionTools; viewport: viewport; anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 12; z: 10 }
    Connections {
        target: App.inspectionTools
        function onBookmarkRequested(values, orthographic, name) { viewport.applyBookmark(values,orthographic,name); }
    }
    Canvas {
        id: anchorMarkers; anchors.fill: parent
        visible: App.runtime.state.anchors && !App.runtime.state.hidden_categories.includes("anchors") && !!viewport.selected.id
        onPaint: {
            const ctx=getContext("2d"), points=viewport.selected.anchors || [];
            ctx.clearRect(0,0,width,height);
            for (let i=0;i<points.length;i+=3) {
                const p=view.mapFrom3DScene(Qt.vector3d(points[i],points[i+2],-points[i+1]));
                ctx.fillStyle=i === 0 ? "#ffcc64" : "#7bdcff";
                ctx.beginPath(); ctx.arc(p.x,p.y,i === 0 ? 6 : 3,0,2*Math.PI); ctx.fill();
            }
        }
    }
    Column {
        anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 14; spacing: 5
        width: parent.width-28
        MusclePaintReadout { width: parent.width }
        Label { text: viewport.viewName + (viewport.orthographic ? " · Orthographic" : " · Perspective"); color: Theme.muted; font.pixelSize: 11 }
        Label { visible: viewport.snapping; text: "Wheel: surface offset · Middle click: reset · Release snapping modifier: reset"; color: Theme.snapColor; font.pixelSize: 11 }
        UiNotice { text: App.runtime.state.publishing > 0 ? "Preparing viewport · previous geometry remains visible" : "" }
        Label {
            visible: App.runtime.state.diagnostics
            text: Object.entries(App.runtime.metrics).map(function(pair) {
                return pair[0].replace(/_/g," ") + " " + pair[1].p95_ms.toFixed(1) + " ms";
            }).join(" · ")
            font.pixelSize: 10; color: Theme.muted; width: parent.width; wrapMode: Text.WordWrap
        }
    }
    ColumnLayout {
        anchors.centerIn: parent; width: Math.min(360, parent.width - 28); spacing: Theme.gap
        visible: App.runtime.state.object_count === 0 && !viewport.drawing
        Rectangle {
            Layout.alignment: Qt.AlignHCenter
            Layout.preferredWidth: 54; Layout.preferredHeight: 54
            radius: 12; color: Theme.panel; border.color: Theme.border
            Image { anchors.centerIn: parent; source: "icons/mesh.svg"; sourceSize: Qt.size(29, 29) }
        }
        Label {
            text: "New project"; color: Theme.text; font.pixelSize: 26; font.weight: Font.DemiBold
            Layout.alignment: Qt.AlignHCenter; Layout.bottomMargin: Theme.gap
        }
        UiButton {
            objectName: "emptyAddPrimitive"; text: "Add a primitive"; primary: true
            Layout.alignment: Qt.AlignHCenter; Layout.preferredWidth: 158; Layout.preferredHeight: 36
            onClicked: viewport.createRequested()
        }
        RowLayout {
            Layout.alignment: Qt.AlignHCenter; spacing: Theme.gap
            UiButton { objectName: "emptyOpenProject"; text: "Open project…"; glyph: "folder"; flatStyle: true; onClicked: viewport.openRequested() }
            UiButton { text: "Import graph SCP…"; glyph: "import"; flatStyle: true; onClicked: viewport.importRequested() }
        }
    }
    Timer {
        id: cameraSave; interval: 250; onTriggered: viewport.storeCamera()
    }
    Timer {
        interval: 33; repeat: true; running: true
        onTriggered: {
            if (viewport.pointerPosition.x !== viewport.previousPointer.x ||
                viewport.pointerPosition.y !== viewport.previousPointer.y || viewport.cameraDirty) {
                if (viewport.pointerPosition.x >= 0 && !viewport.insertionPreview && !viewport.transforming) viewport.rayAt(viewport.pointerPosition.x,viewport.pointerPosition.y,false);
                viewport.previousPointer = viewport.pointerPosition;
                viewport.cameraDirty = false;
            }
            viewport.refreshOverlays();
        }
    }
    Connections {
        target: App.viewport
        function onFrameRequested(values) {
            cameraOrigin.position = Qt.vector3d(values[0],values[2],-values[1]);
            viewport.distance = values[3]; viewport.cameraDirty = true;
            cameraSave.restart();
        }
        function onCameraRequested(values, orthographic) {
            viewport.restoringCamera = true;
            viewport.preservedCamera = null;
            viewport.viewName = "User view";
            cameraOrigin.position = Qt.vector3d(values[0],values[2],-values[1]);
            cameraOrigin.eulerRotation = Qt.vector3d(values[3],values[4],values[5]);
            viewport.distance = values[6]; viewport.orthographic = orthographic;
            viewport.restoringCamera = false; cameraSave.stop(); viewport.cameraDirty = true;
        }
        function onChanged() { viewport.refreshOverlays(); }
    }
}

