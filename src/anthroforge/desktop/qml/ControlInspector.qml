import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property string page
    signal deleteRequested(string entity)
    readonly property var item: App.authoring.state
    readonly property var scps: App.selection.treeRows.filter(row=>!row.is_control)
    readonly property var reference: App.authoring.selectedComponent
    readonly property var parents: { const revision=App.runtime.state.revision; const selected=App.selection.selectedId; return App.construction.ordinaryParents(); }
    Layout.fillWidth: true; spacing: 10
    function set(key,value) { App.authoring.setting("control.update",key,value); }
    UiSection {
        inlineContent: true; title: "Cage resolution"; visible: panel.page === "Cage resolution" && panel.item.kind === "LATTICE"
        ColumnLayout {
            Layout.fillWidth: true
            RowLayout {
                Layout.fillWidth: true
                Label { text: "Axis"; color: Theme.muted; Layout.preferredWidth: 29 }
                Label { text: "Points"; color: Theme.muted; Layout.preferredWidth: 54 }
                Label { text: "Interpolation"; color: Theme.muted; Layout.fillWidth: true }
            }
            Repeater {
                model: 3
                RowLayout {
                    required property int index
                    Layout.fillWidth: true
                    Label { text: ["U","V","W"][index]; Layout.preferredWidth: 29; color: Theme.text }
                    UiNumberField {
                        objectName: "cageResolution" + index
                        Accessible.name: "Cage points " + ["U","V","W"][index]
                        propertyReference: ({target:panel.item.id,path:["resolution"],component:index})
                        Layout.preferredWidth: 54; decimals: 0; step: 1; minimum: 2
                        value: (panel.item.resolution || [2,2,2])[index]
                        onEdited: number => { const v=panel.item.resolution.slice(); v[index]=Math.round(number); App.authoring.edit("lattice.resize",{control:panel.item.id,resolution:v}) }
                    }
                    UiCombo {
                        Accessible.name: "Interpolation " + ["U","V","W"][index]
                        enumLabels:true; Layout.fillWidth: true; model: ["LINEAR","CARDINAL","CATMULL_ROM","BSPLINE"]
                        currentIndex: model.indexOf((panel.item.interpolation || [])[index])
                        onActivated: { const v=panel.item.interpolation.slice(); v[index]=currentText; panel.set("interpolation",v) }
                    }
                }
            }
        }
    }
    UiSection {
        inlineContent: true; title: "Cage points and weights"; expanded: true; visible: panel.page === "Cage weights" && panel.item.kind === "LATTICE"
        hint: "Select cage points in the viewport. Ctrl-click extends selection."
        UiCheck { text: "Outside points only"; checked: panel.item.outside || false; onClicked: panel.set("outside",checked) }
        NumericSetting { live: false; label: "Select point index"; value: panel.reference.index || 0; decimals: 0; onEdited: value => { const row=App.authoring.componentRows.find(r=>r.index===Math.round(value)); if(row) App.authoring.selectComponent(row.key,false); } }
        VectorSetting { propertyReference: ({target:panel.item.id,path:["points","#"+panel.reference.index]}); label: "Selected point · cage coordinates"; values: panel.reference.local || [0,0,0]; enabled: panel.reference.index !== undefined; onEdited: values => App.authoring.edit("lattice.point",{control:panel.item.id,index:panel.reference.index,position:values}) }
        WeightValues {  values: panel.item.weights || []; bulkLabel: "Cage weights, comma separated"; onEdited: weights => panel.set("weights",weights) }
    }
    DeformerStack { item: panel.item; visible: panel.page === "Deformers" && panel.item.kind === "LATTICE" }
    UiSection { inlineContent: true; title: "Local transform"; visible: panel.page === "Transform"; expanded: panel.item.kind === "HOOK"
        Repeater {
            model: ["Position", "Rotation · °", "Scale"]
            VectorSetting { propertyReference: ({target:panel.item.id,path:["transform",["position","rotation","scale"][index]]}); required property int index; required property string modelData; label: modelData; length: index === 0; values: (panel.item.trs || [0,0,0,0,0,0,1,1,1]).slice(index*3,index*3+3)
                onEdited: values => { const trs=(panel.item.trs || [0,0,0,0,0,0,1,1,1]).slice(); for(let i=0;i<3;i++) trs[index*3+i]=values[i]; App.authoring.edit("control.transform",{control:panel.item.id,values:trs}); } }
        }
    }
    StageEditor {
        id: bindingEditor; visible: panel.page === "Bindings"; title: "Bindings"; modesName: "controlBindingMode"
        choices: [{name:"Connections",icon:"chain"}, {name:"Following",icon:"target"}, {name:"Add binding",icon:"plus"}]
        UiSection {
            inlineContent: true; visible: bindingEditor.current === "Connections"; title: panel.item.kind === "HOOK" ? "Connected objects" : "Deforms"
            Label { visible: !(panel.item.bindings || []).length; text: "No bindings yet"; color: Theme.muted }
            Repeater {
                model: panel.item.bindings || []
                ColumnLayout {
                    required property var modelData
                    Layout.fillWidth: true; spacing: 0
                    UiButton { text: modelData.name; glyph: "target"; hint: "Select " + modelData.name; flatStyle: true; alignLeft: true; Layout.fillWidth: true; onClicked: App.selection.select(modelData.owner) }
                    Label { text: modelData.role; Layout.leftMargin: 8; color: Theme.muted; font.pixelSize: 11 }
                }
            }
        }
        UiSection {
            title: "All affected objects"; expanded: false
            visible: bindingEditor.current === "Connections" && (App.selection.selectedData.affected || []).length > 0
            Repeater {
                model: App.selection.treeRows.filter(row => (App.selection.selectedData.affected || []).includes(row.id))
                UiButton { required property var modelData; text: modelData.name; Layout.fillWidth: true; alignLeft: true; flatStyle: true; onClicked: App.selection.select(modelData.id) }
            }
        }
        UiSection {
            title: "Following"; inlineContent: true; visible: bindingEditor.current === "Following"
            Label { text: "Follows"; color: Theme.muted }
            UiCombo { objectName: "controlParent"; Layout.fillWidth: true; model: panel.parents; textRole: "name"; valueRole: "id"; currentIndex: indexOfValue(panel.item.follow || ""); onActivated: App.authoring.edit("control.follow",{control:panel.item.id,entity:currentValue}) }
        }
        UiSection {
            title: "Add binding"; inlineContent: true; visible: bindingEditor.current === "Add binding"
            UiCombo { id: bindTarget; model: panel.scps; currentIndex: -1; displayText: currentIndex < 0 ? "Choose an SCP…" : currentText; textRole: "name"; valueRole: "id"; Layout.fillWidth: true }
            UiButton { text: "Bind to this SCP"; Layout.fillWidth: true; enabled: !!bindTarget.currentValue; onClicked: App.authoring.edit("deformer.add",{control:panel.item.id,target:{owner:bindTarget.currentValue}}) }
        }
    }
}
