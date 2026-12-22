import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property string page
    readonly property alias previewEditor: inflationDraft
    readonly property alias fieldEditor: fields
    readonly property var selected: App.selection.selectedData
    readonly property var item: selected.tissue_settings || ({})
    property string partId: "main"
    property string selectedSide: "a"
    readonly property var sheet: App.drawingTools.state.membrane || ({})
    readonly property bool painting: App.drawingTools.state.mode === "MEMBRANE_EDIT"
        && sheet.tissue === selected.id && ["Thickness", "Erase thickness", "Add pin", "Move pin", "Remove pin"].includes(sheet.action)
    readonly property string side: !item.both_sides ? "a" : painting ? sheet.side : selectedSide
    readonly property var part: item.parts?.find(p=>p.id===partId) || item.parts?.[0] || ({})
    readonly property var inflation: inflationDraft.values
    readonly property bool directSheet: !!selected.tissue_direct
    readonly property bool muscleMode: directSheet || ["DISTRIBUTED","CTRL_POINT","SECTION_PROFILE"].includes(inflation.mode)
    Layout.fillWidth: true; spacing: Theme.gap
    function configure(key,value) { const changes={}; changes[key]=value; App.runtime.run("tissue.configure",{target:selected.id,changes:changes}); }
    function inflate(key,value) { inflationDraft.edit(key,value); }
    function connector(width,fullness) { App.runtime.run("tissue.connector",{target:selected.id,part:part.id,width:width,fullness:fullness}); }
    onSideChanged: selectedSide = side
    function selectSide(index) {
        const choice = index === 1 ? "b" : "a"
        if (painting) App.drawingTools.membraneAction("", {side: choice})
        else selectedSide = choice
    }
    StageEditor {
        id: shapeMode; title: "Shape"; modesName: "tissueShapeMode"; visible: panel.page === "Shape"
        choices: [{name:"Inflation",icon:"inflate"}]
            .concat(panel.directSheet ? [{name:"Customize",icon:"inflate"}] : [],
                    panel.muscleMode || panel.selected.tissue_domain !== "POINT" || panel.part.id !== "main" ? [{name:"Envelope",icon:"shell"}] : [],
                    panel.muscleMode ? [{name:"Smoothing",icon:"falloff"}] : [],
                    panel.directSheet || !panel.muscleMode ? [{name:"Relaxation",icon:"projection"}] : [])
        RowLayout {
            Layout.fillWidth: true; visible: (panel.item.parts || []).length > 1 || !!panel.item.both_sides
            UiCombo { objectName: "tissuePart"; visible: model.length>1; Layout.fillWidth: true; textRole: "label"; model: (panel.item.parts || []).map((p,i)=>({id:p.id,label:i ? "Branch "+i : "Main"})); currentIndex: Math.max(0,model.findIndex(p=>p.id===panel.partId)); onActivated: panel.partId=model[currentIndex].id }
            UiCombo { objectName: "tissueSide"; visible: panel.item.both_sides || false; Layout.fillWidth: true; model: ["Side A","Side B"]; currentIndex: panel.side==="b" ? 1 : 0; onActivated: panel.selectSide(currentIndex) }
        }
        ColumnLayout {
            visible: shapeMode.current === "Inflation"; Layout.fillWidth: true
            UiButton {
                Layout.fillWidth: true
                visible: panel.directSheet && !App.drawingTools.state.guide_active
                text: "Paint thickness"
                glyph: "brush"
                onClicked: App.drawingTools.membraneAction("Thickness", {side:panel.side})
            }
            UiButton {
                Layout.fillWidth: true
                visible: panel.directSheet && !App.drawingTools.state.guide_active
                text: "Edit shared Membrane"
                glyph: "curve-points"
                onClicked: App.drawingTools.membraneAction("Grab", {})
            }
            UiCheck {
                objectName: "tissueInflationEnabled"
                text: "Enabled"
                checked: panel.inflation.enabled ?? true
                onClicked: {
                    panel.inflate("enabled", checked)
                    checked = Qt.binding(() => panel.inflation.enabled ?? true)
                }
            }
            UiEnumCombo { objectName: "tissueInflationMode"; Layout.fillWidth: true; codes: panel.selected.tissue_modes || []; value:panel.inflation.mode || ""; hint:"Choose how the tissue gains volume"; onChosen:code=>panel.inflate("mode",code) }
            DirectInflation {
                visible: panel.directSheet
                target: panel.selected.id || ""
                part: panel.part.id || "main"
                side: panel.side
                settings: panel.inflation
                previewing: inflationDraft.editing
                onEdited: (key, value) => panel.inflate(key, value)
            }
            TissueProfile { propertyBase: ({target:panel.selected.id,path:["parts","@"+panel.part.id,panel.side,"inflation","profile"]}); visible: panel.inflation.mode === "SECTION_PROFILE"; profile: panel.inflation.profile || ({}); previewing: inflationDraft.editing; onEdited: value=>panel.inflate("profile",value); onResetRequested: inflationDraft.reset("PROFILE") }
            TissueControl { propertyBase: ({target:panel.selected.id,path:["parts","@"+panel.part.id,panel.side,"inflation"]}); visible: panel.inflation.mode === "CTRL_POINT"; inflation: panel.inflation; canManipulate: !inflationDraft.editing; onEdited: (key,value)=>panel.inflate(key,value); onResetRequested: inflationDraft.reset("CONTROL"); onEditRequested: App.authoring.editTissueControl(panel.part.id,panel.side) }
            NumericSetting {
                live: !inflationDraft.editing
                propertyReference: ({target: panel.selected.id,
                    path: ["parts", "@" + panel.part.id, panel.side, "inflation", "minimum"]})
                visible: panel.directSheet || panel.inflation.mode === "NORMAL"
                label: "Minimum thickness"
                length: true
                decimals: lengthDecimals(4)
                value: panel.inflation.minimum || 0
                onEdited: value => panel.inflate("minimum", value)
            }
            NumericSetting { live: !inflationDraft.editing; propertyReference: ({target:panel.selected.id,path:["parts","@"+panel.part.id,panel.side,"inflation","power"]}); visible: panel.directSheet || ["NORMAL","PROFILE"].includes(panel.inflation.mode); minimum: 0.0001; maximum: 1000; label: "Profile power"; value: panel.inflation.power ?? 1; onEdited: value => panel.inflate("power",value) }
            NumericSetting { live: !inflationDraft.editing; propertyReference: ({target:panel.selected.id,path:["parts","@"+panel.part.id,panel.side,"inflation","width"]}); visible: panel.inflation.mode === "PROFILE"; label: "Half-width"; length: true; value: panel.inflation.width || 0; onEdited: value => panel.inflate("width",value) }
            NumericSetting { live: !inflationDraft.editing; propertyReference: ({target:panel.selected.id,path:["parts","@"+panel.part.id,panel.side,"inflation","segments"]}); visible: panel.inflation.mode === "PROFILE"; label: "Profile segments"; decimals: 0; value: panel.inflation.segments || 11; onEdited: value => panel.inflate("segments",Math.round(value)) }
            NumericSetting { live: !inflationDraft.editing; propertyReference: ({target:panel.selected.id,path:["parts","@"+panel.part.id,panel.side,"inflation","endpoint_taper"]}); visible: panel.inflation.mode === "PROFILE"; label: "Endpoint taper"; value: panel.inflation.endpoint_taper || 0; onEdited: value => panel.inflate("endpoint_taper",value) }
            ConstrainedField {
                visible: panel.directSheet
                enabled: !inflationDraft.editing
                target: panel.selected.id || ""
                side: panel.side
                pins: panel.part[panel.side]?.pins || []
                activeTool: panel.painting && panel.sheet.action.endsWith("pin")
            }
            Repeater {
                model: panel.inflation.mode === "RADIAL" ? ["X","Y","Z"] : []
                NumericSetting { live: !inflationDraft.editing; propertyReference: ({target:panel.selected.id,path:["parts","@"+panel.part.id,panel.side,"inflation","scale"]}); required property string modelData; required property int index; label: "Scale " + modelData; value: panel.inflation.scale?.[index] ?? 1; onEdited: value => { let scale=Array.from(panel.inflation.scale); scale[index]=value; panel.inflate("scale",scale); } }
            }
        }
        ColumnLayout {
            visible: shapeMode.current === "Envelope"; Layout.fillWidth: true
            UiSection { title:"Boundary & taper"; stateKey:"tissue/boundary"; visible:panel.muscleMode && !panel.directSheet; expanded:false
                NumericSetting { live: !inflationDraft.editing; propertyReference: ({target:panel.selected.id,path:["parts","@"+panel.part.id,panel.side,"inflation","boundary_band"]}); visible: panel.muscleMode; label: "Boundary band · samples"; value: panel.inflation.boundary_band || 0; onEdited: value => panel.inflate("boundary_band",value) }
                NumericSetting { live: !inflationDraft.editing; propertyReference: ({target:panel.selected.id,path:["parts","@"+panel.part.id,panel.side,"inflation","boundary_strength"]}); visible: panel.muscleMode; label: "Boundary attenuation"; value: panel.inflation.boundary_strength || 0; onEdited: value => panel.inflate("boundary_strength",value) }
                NumericSetting { live: !inflationDraft.editing; propertyReference: ({target:panel.selected.id,path:["parts","@"+panel.part.id,panel.side,"inflation","boundary_power"]}); objectName: "tissueBoundaryPower"; visible: panel.muscleMode; label: "Boundary power"; minimum: 0.0001; maximum: 1000; value: panel.inflation.boundary_power ?? 1; hint: "Shape the inflation transition away from the boundary"; onEdited: value => panel.inflate("boundary_power",value) }
                NumericSetting { live: !inflationDraft.editing; propertyReference: ({target:panel.selected.id,path:["parts","@"+panel.part.id,panel.side,"inflation","length_taper"]}); visible: panel.muscleMode; label: "Longitudinal taper"; value: panel.inflation.length_taper || 0; onEdited: value => panel.inflate("length_taper",value) }
            }
            UiCheck { visible: panel.selected.tissue_domain !== "POINT"; text: "Reverse side"; checked: panel.item.reverse || false; onClicked: panel.configure("reverse",checked) }
            UiCheck {
                objectName: "tissueBothSides"
                visible: panel.muscleMode
                text: "Two-sided envelope"
                checked: !!panel.item.both_sides
                onClicked: {
                    panel.configure("both_sides", checked)
                    checked = Qt.binding(() => !!panel.item.both_sides)
                }
            }
            TissueSideCopy { visible: panel.muscleMode && !!panel.item.both_sides; enabled: !inflationDraft.editing; target: panel.selected.id || ""; part: panel.part.id || "main"; multipleParts: (panel.item.parts || []).length>1 }
        }
        StudioShape {
            objectName: "tissueCustomize"
            visible: shapeMode.current === "Customize" && panel.directSheet
            values: panel.item.morphology || ({})
            onEdited: changes => App.runtime.run("tissue.morphology", {target:panel.selected.id, changes:changes})
        }
        TissueInflationDraft { id: inflationDraft; target: panel.selected.id || ""; part: panel.part.id || "main"; side: panel.side; inflation: panel.part[panel.side]?.inflation || ({}) }
        UiSection {
            visible: shapeMode.current === "Envelope" && panel.part.id !== "main"; title: "Branch connector"; expanded: false
            NumericSetting { propertyReference: ({target:panel.selected.id,path:["parts","@"+panel.part.id,"connector_width"]}); label: "Width"; value: panel.part.connector_width ?? 0.25; onEdited: value=>panel.connector(value,panel.part.connector_fullness) }
            NumericSetting { propertyReference: ({target:panel.selected.id,path:["parts","@"+panel.part.id,"connector_fullness"]}); label: "Fullness"; length: true; value: panel.part.connector_fullness || 0; onEdited: value=>panel.connector(panel.part.connector_width,value) }
        }
        TissueSmoothing { propertyBase: ({target:panel.selected.id,path:["parts","@"+panel.part.id,panel.side,"smoothing"]}); inlineContent: true; visible: shapeMode.current === "Smoothing" && panel.muscleMode; settings: panel.part[panel.side]?.smoothing || ({}); diagnostic: panel.item.diagnostics?.find(d=>d.stage==="rest" && d.part===panel.part.id && d.side===panel.side); onEdited: (key,value)=>{const changes={}; changes[key]=value; App.runtime.run("tissue.smoothing",{target:panel.selected.id,part:panel.part.id,side:panel.side,changes:changes});} }
        TissueRelaxation { visible: shapeMode.current === "Relaxation"; inlineContent: true; item: panel.item; supported: panel.directSheet || !panel.muscleMode }
    }
    TissueRegions { visible: panel.page === "Weights & regions"; item: panel.item; masks: panel.selected.tissue_masks || [] }
    TissueFields { id: fields; visible: panel.page === "Weights & regions"; item: panel.item }
    ColumnLayout {
        objectName: "tissueEvaluation"; Layout.fillWidth: true; visible: panel.page === "Evaluation"
        NumericSetting { propertyReference: ({target:panel.selected.id,path:["resolution"]}); label: "Surface resolution"; decimals: 0; value: panel.item.resolution || 24; onEdited: value => panel.configure("resolution",Math.round(value)) }
        UiCombo { enumLabels:true; Layout.fillWidth: true; model: ["INHERIT","LIVE","ON_RELEASE","MANUAL"]; currentIndex: Math.max(0,model.indexOf(panel.item.update_mode)); onActivated: App.runtime.run("update_mode",{entity:panel.selected.id,mode:currentText}) }
        UiButton { text: "Recalculate"; Layout.fillWidth: true; onClicked: App.runtime.run("evaluate",{entities:[panel.selected.id]}) }
    }
    Label {
        text: panel.selected.geometryLabel || ""
        visible: panel.page === "Evaluation" && !!text; color: Theme.muted; Layout.fillWidth: true; wrapMode: Text.WordWrap
    }
    ColumnLayout { Layout.fillWidth: true; visible: panel.page === "Source & settings"
    UiButton { objectName:"retargetTissueSource"; text:"Change source…"; Layout.fillWidth:true; enabled:App.tissueRetarget.eligibility.start?.available || false; hint:App.tissueRetarget.eligibility.start?.reason || "Choose new attached construction and review affected settings."; onClicked:App.tissueRetarget.choose(panel.selected.id) }
    UiSection {
        title:"Apply preset"; expanded:false
        UiCombo { objectName:"tissueApplyPreset"; Layout.fillWidth:true; model:panel.selected.tissue_presets || []; textRole:"name"; valueRole:"id"; currentIndex:Math.max(0,model.findIndex(p=>p.id===panel.item.preset)); hint:"Start from a preset configuration. Resets inflation, relaxation and preset-owned constraints.
Custom fields, regions and source stay unchanged."; onActivated:App.runtime.run("tissue.preset.apply",{target:panel.selected.id,preset:currentValue}) }
    }

    UiButton { objectName: "tissueMakeIndependent"; text: "Make source independent"; Layout.fillWidth: true; onClicked: App.runtime.run("consumer.make_independent",{entity:panel.selected.id}) }
    UiField {
        id: classification; objectName: "tissueClassification"; Layout.fillWidth: true
        Accessible.name: "Tissue classification"; placeholderText: "Classification"
        Binding { target: classification; property: "text"; when: !classification.activeFocus; value: panel.item.classification || "" }
        onEditingFinished: if(text !== panel.item.classification) panel.configure("classification",text)
    }

    }
}
