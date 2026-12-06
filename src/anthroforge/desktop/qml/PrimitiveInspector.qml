import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    signal inspectRequested()
    readonly property var item: App.authoring.state
    readonly property var primitive: item.primitive || {}
    readonly property var curves: item.curves || []
    readonly property var curve: curves[curveChoice.currentIndex] || curves[0] || {}
    readonly property var use: (item.uses || []).find(u => u.curve === curve.id) || {}
    readonly property var points: curve.points || []
    readonly property var point: points[pointChoice.currentIndex] || {}
    readonly property var piece: (primitive.pieces || []).find(p => p.curve === curve.id) || {}
    readonly property var highlightedPiece: visible && (lengthField.interacting || positionField.interacting) ? piece : ({})
    readonly property bool topologyLocked: (item.topology_dependents || []).length > 0
    Layout.fillWidth: true; spacing: 8
    function primitiveSetting(key,value) { App.authoring.setting("primitive.update",key,value); }
    function curveSetting(key,value) { const args={entity:item.id,curve:curve.id}; args[key]=value; App.authoring.edit("curve.update",args); }
    function pointSetting(key,value) { const args={entity:item.id,curve:curve.id,point:point.id}; args[key]=value; App.authoring.edit("point.update",args); }
    function pieceSetting(key,value) { const args={entity:item.id,piece:piece.id}; args[key]=value; App.authoring.edit("body.update",args); }
    function syncSelection() {
        const selected=App.authoring.selectedComponent;
        if(!selected.curve || !selected.point) return;
        const curveIndex=panel.curves.findIndex(c=>c.id===selected.curve);
        if(curveIndex<0) return;
        curveChoice.currentIndex=curveIndex;
        pointChoice.currentIndex=panel.curves[curveIndex].points.findIndex(p=>p.id===selected.point);
    }
    Connections { target: App.authoring; function onChanged() { panel.syncSelection(); } }
    UiSection {
        title: "Body piece"; visible: !!panel.piece.id
        UiCombo {
            visible: panel.curves.length > 1; Layout.fillWidth: true; model: panel.curves; textRole: "name"
            currentIndex: curveChoice.currentIndex; onActivated: index => curveChoice.currentIndex = index
        }
        UiCombo { Accessible.name: "Body cross-section"; enumLabels:true; Layout.fillWidth: true; model: ["BOX","CYLINDER","CAPSULE"]; currentIndex: Math.max(0,model.indexOf(panel.piece.shape)); enabled: !panel.topologyLocked; onActivated: panel.pieceSetting("shape",currentText) }
        NumericSetting { propertyReference: ({target:panel.item.id,path:["primitive","pieces","@"+panel.piece.id,"width"]}); length: true; label: "Width"; value: panel.piece.width || .1; onEdited: value => panel.pieceSetting("width",value) }
        NumericSetting { propertyReference: ({target:panel.item.id,path:["primitive","pieces","@"+panel.piece.id,"depth"]}); length: true; label: "Depth"; value: panel.piece.depth || .1; onEdited: value => panel.pieceSetting("depth",value) }
        UiCheck { text: "Fit entire curve"; checked: panel.piece.fit === undefined || panel.piece.fit; onClicked: panel.pieceSetting("fit",checked) }
        NumericSetting { id: lengthField; propertyReference: ({target:panel.item.id,path:["primitive","pieces","@"+panel.piece.id,"length"]}); length: true; label: "Fixed length"; value: panel.piece.length || 1; enabled: !panel.piece.fit; onEdited: value => panel.pieceSetting("length",value) }
        NumericSetting { id: positionField; propertyReference: ({target:panel.item.id,path:["primitive","pieces","@"+panel.piece.id,"position"]}); length: true; label: "Position along curve"; value: panel.piece.position || 0; onEdited: value => panel.pieceSetting("position",value) }
        UiButton { text: "Guide · " + (panel.curve.name || ""); glyph: "curve-points"; flatStyle: true; alignLeft: true; Layout.fillWidth: true; onClicked: App.selection.select(panel.curve.id) }
        UiSection { title: "Base topology"; expanded: false
        NumericSetting { propertyReference: ({target:panel.item.id,path:["primitive","pieces","@"+panel.piece.id,"sides"]}); label: "Radial sides"; value: panel.piece.sides || 16; decimals: 0; enabled: !panel.topologyLocked; onEdited: value => panel.pieceSetting("sides",Math.round(value)) }
        NumericSetting { propertyReference: ({target:panel.item.id,path:["primitive","pieces","@"+panel.piece.id,"subdivision"]}); label:"Base subdivision"; value:panel.piece.subdivision || 0; decimals:0; minimum:0; maximum:5; enabled:!panel.topologyLocked; onEdited:value=>panel.pieceSetting("subdivision",Math.round(value)) }
        }
    }
    UiButton { visible: panel.topologyLocked; text: "Topology locked · Show blockers"; onClicked: panel.inspectRequested(); flatStyle: true }
    SegmentChainInspector { visible: panel.primitive.kind === "SEGMENT_CHAIN"; item: panel.item; topologyLocked: panel.topologyLocked }
    UiCombo {
        visible: panel.item.editing && panel.primitive.kind === "BODY"; Layout.fillWidth: true
        Accessible.name: "Editable components"; model: ["Curve points", "Base vertices · Hook assignment"]
        currentIndex: panel.item.category === "BASE" ? 1 : 0
        onActivated: App.authoring.setCategory(currentIndex === 1 ? "BASE" : "CURVE")
    }
    UiSection {
        title: panel.item.standalone ? "Curve settings" : "Construction quality"; expanded: false; stateKey:"primitive/quality"
        Label { visible: !panel.item.standalone; text: ({LOFT:"Ordered curve loft",BODY:"Curve-deformed body",SEGMENT_CHAIN:"Segment chain",IMPORTED:"Imported mesh"})[panel.primitive.kind] || ""; color: Theme.text }
        CurveEngine { objectName: "standaloneEngine"; visible: !!panel.item.standalone; curve: panel.curve; enabled: !panel.topologyLocked }
        Label { visible: panel.topologyLocked; text: "Topology locked by child or surface attachments"; color: Theme.accent; wrapMode: Text.WordWrap; Layout.fillWidth: true }
        NumericSetting { propertyReference: ({target:panel.item.id,path:["primitive","samples"]}); objectName: "primitiveSamples"; visible: !panel.item.standalone && ["BODY","LOFT"].includes(panel.primitive.kind); label: "Samples"; value: panel.primitive.samples || 32; decimals: 0; enabled: !panel.topologyLocked; onEdited: value => panel.primitiveSetting("samples",Math.round(value)) }
        NumericSetting { propertyReference: ({target:panel.item.id,path:["primitive","strips"]}); visible: panel.primitive.kind === "LOFT"; label: "Across each strip"; value: panel.primitive.strips || 1; decimals: 0; enabled: !panel.topologyLocked; onEdited: value => panel.primitiveSetting("strips",Math.round(value)) }
        NumericSetting { propertyReference: ({target:panel.item.id,path:["primitive","start"]}); visible: panel.primitive.kind === "LOFT"; label: "Sampling start"; value: panel.primitive.start || 0; onEdited: value => panel.primitiveSetting("start",value) }
        NumericSetting { propertyReference: ({target:panel.item.id,path:["primitive","span"]}); visible: panel.primitive.kind === "LOFT"; label: "Sampling span"; value: panel.primitive.span || 1; onEdited: value => panel.primitiveSetting("span",value) }
        UiCheck { visible: panel.primitive.kind === "LOFT"; text: "Cap closed cross-sections"; checked: panel.primitive.caps || false; enabled: !panel.topologyLocked; onClicked: panel.primitiveSetting("caps",checked) }
        UiNotice { active: panel.visible; text: panel.item.result?.status === "pending" ? "Pending changes В· last accepted geometry shown" : "" }
        UiNotice { active: panel.visible; text: panel.item.result?.pending?.length>0 ? "Using accepted support В· upstream changes pending" : "" }
        UiButton { objectName:"replaceImportedMesh"; text:"Replace source mesh"; Layout.fillWidth:true; enabled:App.meshReplacement.eligibility.start?.available || false; hint:App.meshReplacement.eligibility.start?.reason || "Replace the imported mesh while reviewing affected attachments."; visible:panel.primitive.kind==="IMPORTED"; onClicked:App.meshReplacement.choose(panel.item.id) }
    }
    ParametricInspector { curve: panel.curve; visible: panel.item.standalone && panel.curve.engine === "PARAMETRIC" }
    UiSection { title:"Fiber supports"; stateKey:"fiber/supports"; visible:panel.curve.bindings !== undefined; expanded:false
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
    SymmetricConstruction { curve: panel.curve; topologyLocked: panel.topologyLocked }
    UiSection {
        title: "Curves"; visible: panel.item.editing && panel.curves.length > 0
        UiCombo { id: curveChoice; objectName: "curveChoice"; Layout.fillWidth: true; model: panel.curves; textRole: "name" }
        ColumnLayout {
            visible: !panel.item.standalone; Layout.fillWidth: true
            UiCombo { Layout.fillWidth: true; model: ["Shape and transform","Shape only"]; currentIndex: panel.use.mode === "SHAPE_ONLY" ? 1 : 0; hint: "Switching preserves current placement"; onActivated: App.runtime.run("primitive.curve_mode",{entity:panel.item.id,curve:panel.curve.id,mode:currentIndex===1?"SHAPE_ONLY":"SHAPE_AND_TRANSFORM"}) }
            UiCheck { text: "Reverse direction"; checked: panel.use.reverse || false; onClicked: App.runtime.run("primitive.curve_reverse",{entity:panel.item.id,curve:panel.curve.id,enabled:checked}) }
            UiCheck { objectName:"curveSampleOverride"; text:"Override sample count"; enabled:!panel.topologyLocked; checked:panel.use.samples!==null && panel.use.samples!==undefined; onClicked:App.runtime.run("consumer.sampling",{entity:panel.item.id,curve:panel.curve.id,samples:checked ? panel.primitive.samples : null}) }
            NumericSetting { objectName:"curveSamples"; visible:!!panel.use.samples; label:panel.primitive.kind==="LOFT" ? "Minimum loft samples" : "Curve samples"; decimals:0; value:panel.use.samples || 32; enabled:!panel.topologyLocked; onEdited:value=>App.runtime.run("consumer.sampling",{entity:panel.item.id,curve:panel.curve.id,samples:Math.round(value)}) }
            Label { Layout.fillWidth: true; wrapMode: Text.WordWrap; color: Theme.muted; text: "Used by: "+(panel.use.users || []).map(u=>u.name).join(", ") }
            RowLayout {
                UiButton { text: "Select source"; onClicked: App.selection.select(panel.curve.id) }
                UiButton { text: "Make independent"; hint: "Copy this consumer's source with new identities"; onClicked: App.runtime.run("primitive.make_independent",{entity:panel.item.id,curve:panel.curve.id}) }
            }
        }
        RowLayout {
            visible: !panel.item.standalone
            UiButton { text: "Add"; enabled: !panel.topologyLocked; onClicked: App.authoring.edit("curve.add",{entity:panel.item.id}) }
            UiButton { text: "Copy"; enabled: !panel.topologyLocked; onClicked: App.authoring.edit("curve.add",{entity:panel.item.id,source:panel.curve.id}) }
            UiButton { text: "Remove"; enabled: !panel.topologyLocked; onClicked: App.authoring.edit("curve.remove",{entity:panel.item.id,curve:panel.curve.id}) }
        }
        RowLayout {
            visible: !panel.item.standalone
            Repeater {
                model: [-1,1]
                UiButton { required property int modelData; text: modelData<0 ? "Earlier" : "Later"; enabled: !panel.topologyLocked && curveChoice.currentIndex+modelData>=0 && curveChoice.currentIndex+modelData<panel.curves.length
                    onClicked: { const ids=panel.curves.map(c=>c.id), i=curveChoice.currentIndex, j=i+modelData; [ids[i],ids[j]]=[ids[j],ids[i]]; App.authoring.edit("curve.order",{entity:panel.item.id,curves:ids}); curveChoice.currentIndex=j; } }
            }
        }
        UiCheck { text: "Closed curve"; checked: panel.curve.closed || false; enabled: !panel.topologyLocked; onClicked: panel.curveSetting("closed",checked) }
        NumericSetting { propertyReference: ({target:panel.curve.id,path:["engine_settings","resolution"]}); visible: panel.curve.engine === "BEZIER"; label: "Curve evaluation resolution"; value: panel.curve.resolution || 24; decimals: 0; enabled: !panel.topologyLocked; onEdited: value => panel.curveSetting("resolution",Math.round(value)) }
        CurveEngine { objectName: "primitiveEngine"; visible: !panel.item.standalone; curve: panel.curve; enabled: !panel.topologyLocked }
        RoutingSettings { curve: panel.curve; topologyLocked: panel.topologyLocked }
        ParametricInspector { curve: panel.curve; visible: !panel.item.standalone && panel.curve.engine === "PARAMETRIC" }
        UiCheck { visible: panel.primitive.kind === "LOFT"; text: "Override sampling range"; checked: panel.curve.start !== null && panel.curve.start !== undefined; onClicked: { panel.curveSetting("start",checked?0:null); panel.curveSetting("span",checked?1:null); } }
        NumericSetting { propertyReference: ({target:panel.curve.id,path:["start"]}); visible: panel.primitive.kind === "LOFT" && panel.curve.start !== null; label: "Curve start"; value: panel.curve.start || 0; onEdited: value => panel.curveSetting("start",value) }
        NumericSetting { propertyReference: ({target:panel.curve.id,path:["span"]}); visible: panel.primitive.kind === "LOFT" && panel.curve.span !== null; label: "Curve span"; value: panel.curve.span || 1; onEdited: value => panel.curveSetting("span",value) }
        Label { text: "Control point"; color: Theme.muted }
        FiberBinding { curve: panel.curve; point: panel.point }
        CurveJunction { curve: panel.curve; point: panel.point }
        UiButton { objectName:"splitSCP"; text:"Split into connected SCPs"; visible:panel.primitive.kind === "BODY"; enabled:!!App.authoring.selectedComponent.point; hint:"Split at selected interior guide points; keep children on the first segment and join neighboring ends with shared Hooks."; onClicked:App.authoring.splitSCP() }
        UiCombo { id: pointChoice; objectName: "pointChoice"; Layout.fillWidth: true; model: panel.points.map((p,i)=>"Point "+(i+1)); onActivated: { const rows=App.authoring.componentRows.filter(r=>r.point===panel.point.id && r.part==="position"); if(rows.length) App.authoring.selectComponent(rows[0].key,false); } }
        VectorSetting { propertyReference: ({target:panel.curve.id,path:["points","@"+panel.point.id,"position"]}); enabled: panel.curve.engine !== "PARAMETRIC"; length: true; label: "Point position"; values: panel.point.position || [0,0,0]; onEdited: values => panel.pointSetting("position",values) }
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
        NumericSetting { propertyReference: ({target:panel.curve.id,path:["points","@"+panel.point.id,"tilt"]}); label: "Tilt В· radians"; value: panel.point.tilt || 0; onEdited: value => panel.pointSetting("tilt",value) }
        UiCheck { objectName: "pointProtectedCrease"; text: "Protect crease"; checked: panel.point.protected_crease || false; hint: "Retain this structural point in surfaces built from this curve"; onClicked: panel.pointSetting("protected_crease",checked) }
        RowLayout {
            enabled: panel.curve.engine !== "PARAMETRIC"
            UiButton { text: "Insert point"; onClicked: { const p=(panel.point.position || [0,0,0]).slice(); p[0]+=.1; App.authoring.edit("point.insert",{entity:panel.item.id,curve:panel.curve.id,index:pointChoice.currentIndex+1,point:{position:p}}); } }
            UiButton { text: "Remove point"; enabled: panel.points.length>(panel.curve.closed?3:2); onClicked: App.authoring.edit("point.remove",{entity:panel.item.id,curve:panel.curve.id,point:panel.point.id}) }
        }
    }
    DeformerStack { pieceId: panel.piece.id || ""; visible: !panel.item.standalone; item: panel.item }
    ThicknessInspector { visible: !panel.item.standalone; item: panel.item; topologyLocked: panel.topologyLocked }
    UiSection {
        title: "Calculation"; stateKey: "primitive/calculation"; expanded: false
        UiButton { text: panel.item.standalone ? "Recalculate curve" : "Recalculate this SCP"; Layout.fillWidth: true; onClicked: App.runtime.run("evaluate",{entities:[panel.item.id]}) }
    }
}
