import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property string page
    readonly property var subjects: subjectList()
    function subjectList() {
        if (!item.standalone && !primitive.kind) return []
        let pages = []
        if (curves.length) pages.push("Guide & points")
        if (curve.bindings !== undefined) pages.push("Fiber supports")
        if (item.standalone) pages.push("Curve settings")
        if (primitive.kind === "GRAPH") pages.push("Source mesh")
        return pages.concat("Calculation")
    }
    signal inspectRequested()
    readonly property var item: App.authoring.state
    readonly property var primitive: item.primitive || {}
    readonly property var curves: item.curves || []
    property int guideIndex: 0
    onCurvesChanged: if (guideIndex >= curves.length) guideIndex = 0
    readonly property var curve: curves[panel.guideIndex] || curves[0] || {}
    readonly property var points: curve.points || []
    readonly property var point: points[pointChoice.currentIndex] || {}
    readonly property bool topologyLocked: (item.topology_dependents || []).length > 0
    Layout.fillWidth: true; spacing: 8
    function curveSetting(key,value) { const args={entity:item.id,curve:curve.id}; args[key]=value; App.authoring.edit("curve.update",args); }
    function pointSetting(key,value) { const args={entity:item.id,curve:curve.id,point:point.id}; args[key]=value; App.authoring.edit("point.update",args); }
    function syncSelection() {
        const selected=App.authoring.selectedComponent;
        if(!selected.curve || !selected.point) return;
        const curveIndex=panel.curves.findIndex(c=>c.id===selected.curve);
        if(curveIndex<0) return;
        panel.guideIndex=curveIndex;
        pointChoice.currentIndex=panel.curves[curveIndex].points.findIndex(p=>p.id===selected.point);
    }
    Connections { target: App.authoring; function onChanged() { panel.syncSelection(); } }
    ColumnLayout {
        Layout.fillWidth: true; visible: ["Curve settings","Source mesh"].includes(panel.page)
        CurveEngine { objectName: "standaloneEngine"; visible: !!panel.item.standalone; curve: panel.curve; enabled: !panel.topologyLocked }
        Label { visible: panel.topologyLocked; text: "Topology locked by surface attachments"; color: Theme.accent; wrapMode: Text.WordWrap; Layout.fillWidth: true }
        UiButton { objectName:"replaceImportedMesh"; text:"Replace graph SCP source"; Layout.fillWidth:true; enabled:App.meshReplacement.eligibility.start?.available || false; hint:App.meshReplacement.eligibility.start?.reason || "Replace the bone with another graph SCP file while reviewing affected attachments."; visible:panel.primitive.kind==="GRAPH"; onClicked:App.meshReplacement.choose(panel.item.id) }
    }
    ParametricInspector { curve: panel.curve; visible: panel.page === "Curve settings" && panel.curve.engine === "PARAMETRIC" }
    ColumnLayout {
        Layout.fillWidth: true; visible: panel.page === "Fiber supports"
        FiberSupports { curve:panel.curve; visible:panel.curve.bindings !== undefined }
        NumericSetting {
            objectName: "fiberDisplayRadius"
            live: false
            visible: panel.curve.bindings !== undefined
            label: "Display radius"; length: true; minimum: 0
            value: App.selection.selectedData.fiber_radius || 0
            onEdited: value => App.runtime.run("fiber.presentation", {target:panel.curve.id,radius:value})
        }
    }
    ColumnLayout {
        Layout.fillWidth: true; visible: panel.page === "Guide & points"
        SymmetricConstruction { curve: panel.curve; topologyLocked: panel.topologyLocked }
        UiButton {
            visible: !panel.item.editing; text: "Edit guide points"
            enabled: !!panel.item.component_editing
            onClicked: { App.authoring.setCategory("CURVE"); App.authoring.setEditing(true) }
        }
    }
    StageEditor {
        id: guideEditor; title: "Guide & points"; modesName: "pointSettings"
        choices: [{name:"Point",icon:"curve-points"}, {name:"Point shape",icon:"sliders"}, {name:"Curve",icon:"curve-draw"}]
        Layout.fillWidth: true; visible: panel.page === "Guide & points" && panel.item.editing && panel.curves.length > 0
        ColumnLayout {
            Layout.fillWidth: true; visible: guideEditor.current === "Curve"
            UiCheck { text: "Closed curve"; checked: panel.curve.closed || false; enabled: !panel.topologyLocked; onClicked: panel.curveSetting("closed",checked) }
            NumericSetting { propertyReference: ({target:panel.curve.id,path:["engine_settings","resolution"]}); visible: panel.curve.engine === "BEZIER"; label: "Curve evaluation resolution"; value: panel.curve.resolution || 24; decimals: 0; enabled: !panel.topologyLocked; onEdited: value => panel.curveSetting("resolution",Math.round(value)) }
            RoutingSettings { curve: panel.curve; topologyLocked: panel.topologyLocked }
        }
        ColumnLayout {
            Layout.fillWidth: true; visible: guideEditor.current === "Point"
            UiCombo { id: pointChoice; objectName: "pointChoice"; Layout.fillWidth: true; model: panel.points.map((p,i)=>"Point "+(i+1)); onActivated: { const rows=App.authoring.componentRows.filter(r=>r.point===panel.point.id && r.part==="position"); if(rows.length) App.authoring.selectComponent(rows[0].key,false); } }
            VectorSetting { propertyReference: ({target:panel.curve.id,path:["points","@"+panel.point.id,"position"]}); enabled: panel.curve.engine !== "PARAMETRIC"; length: true; label: "Point position"; values: panel.point.position || [0,0,0]; onEdited: values => panel.pointSetting("position",values) }
            RowLayout {
                ToolIcon { glyph: "point-add"; text: "Insert point"; enabled: panel.curve.engine !== "PARAMETRIC"; onClicked: { const p=(panel.point.position || [0,0,0]).slice(); p[0]+=.1; App.authoring.edit("point.insert",{entity:panel.item.id,curve:panel.curve.id,index:pointChoice.currentIndex+1,point:{position:p}}); } }
                ToolIcon { glyph: "point-remove"; text: "Remove point"; enabled: panel.curve.engine !== "PARAMETRIC" && panel.points.length>(panel.curve.closed?3:2); onClicked: App.authoring.edit("point.remove",{entity:panel.item.id,curve:panel.curve.id,point:panel.point.id}) }
            }
            FiberBinding { curve: panel.curve; point: panel.point }
            CurveJunction { curve: panel.curve; point: panel.point }
        }
        ColumnLayout {
            Layout.fillWidth: true; visible: guideEditor.current === "Point shape"
            Repeater {
                model: ["left","right"]
                ColumnLayout {
                    required property string modelData
                    visible: panel.curve.engine === "BEZIER"
                    Layout.fillWidth: true
                    UiCombo { enumLabels:true; Layout.fillWidth: true; model: ["AUTO","ALIGNED","FREE","VECTOR"]; currentIndex: Math.max(0,model.indexOf(panel.point[modelData+"_mode"])); onActivated: panel.pointSetting(modelData+"_mode",currentText) }
                    VectorSetting { propertyReference: ({target:panel.curve.id,path:["points","@"+panel.point.id,modelData]}); length: true; label: modelData === "left" ? "Left handle" : "Right handle"; values: panel.point[modelData] || [0,0,0]; enabled: panel.point[modelData+"_mode"] === "FREE" || panel.point[modelData+"_mode"] === "ALIGNED"; onEdited: values => panel.pointSetting(modelData,values) }
                }
            }
            NumericSetting { propertyReference: ({target:panel.curve.id,path:["points","@"+panel.point.id,"radius"]}); label: "Radius"; value: panel.point.radius === undefined ? 1 : panel.point.radius; onEdited: value => panel.pointSetting("radius",value) }
            NumericSetting { visible: App.selection.selectedData.kind === "FIBER"; label: "Guide clearance"; length: true; value: panel.point.clearance || 0; onEdited: value => panel.pointSetting("clearance",value) }
            NumericSetting { propertyReference: ({target:panel.curve.id,path:["points","@"+panel.point.id,"tilt"]}); label: "Tilt · radians"; value: panel.point.tilt || 0; onEdited: value => panel.pointSetting("tilt",value) }
            UiCheck { objectName: "pointProtectedCrease"; text: "Protect crease"; checked: panel.point.protected_crease || false; hint: "Retain this structural point in surfaces built from this curve"; onClicked: panel.pointSetting("protected_crease",checked) }
        }

    }
    ColumnLayout {
        Layout.fillWidth: true; visible: panel.page === "Calculation"
        UiNotice { active: panel.visible; text: panel.item.result?.status === "pending" ? "Pending changes · last accepted geometry shown" : "" }
        UiNotice { active: panel.visible; text: panel.item.result?.pending?.length>0 ? "Using accepted support · upstream changes pending" : "" }
        UiButton { text: panel.item.standalone ? "Recalculate curve" : "Recalculate this SCP"; Layout.fillWidth: true; onClicked: App.runtime.run("evaluate",{entities:[panel.item.id]}) }
    }
}
