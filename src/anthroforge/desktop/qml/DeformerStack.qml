import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiSection {
    id: panel
    property string pieceId: ""
    property var item: ({})
    property string dropKey: ""
    function sameTarget(a, b) { return a.stage === b.stage && a.component === b.component }
    function dragTarget(y, source) {
        for (let i = 0; i < bindings.count; ++i) {
            const row = bindings.itemAt(i)
            if (!row || !sameTarget(row.binding.target, source.target)) continue
            const top = row.mapToItem(panel, 0, 0).y
            if (y >= top && y <= top + row.height) return row
        }
        return null
    }
    function moveTo(source, destination) {
        if (!destination || destination === source.id) return
        const group = item.deformers.filter(b => sameTarget(b.target, source.target)).map(b => b.id)
        const from = group.indexOf(source.id), to = group.indexOf(destination)
        if (from < 0 || to < 0) return
        group.splice(to, 0, group.splice(from, 1)[0])
        App.authoring.edit("deformer.order", {target: source.target, bindings: group})
    }
    title: "Deformers" + ((item.deformers || []).length ? " (" + item.deformers.length + ")" : ""); stateKey: "primitive/deformers"; expanded: false
    hint: item.stable_geometry_members === false ? "Edit cage points for local deformation of a Segment Chain." : "Select points in Edit Primitive to bind a Hook to a selection."
    Repeater {
        id: bindings
        model: panel.item.deformers || []
        ColumnLayout {
            id: bindingPanel
            required property var modelData
            readonly property var binding: modelData
            readonly property string controlName: binding.shrinkwrap ? "Target surface" : (App.authoring.state.controls.find(c=>c.id===binding.control) || {}).name || "Missing control"
            Layout.fillWidth: true; spacing: 5
            function set(key,value) { const args={binding:binding.id}; args[key]=value; App.authoring.edit("deformer.update",args); }
            readonly property var siblings: (panel.item.deformers || []).filter(b => panel.sameTarget(b.target,binding.target))
            readonly property int ordinal: siblings.findIndex(b => b.id === binding.id)
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: panel.dropKey === bindingPanel.binding.id ? Theme.accent : Theme.border }
            RowLayout {
                Item {
                    id: grip
                    Layout.preferredWidth: 16; Layout.preferredHeight: 24
                    visible: bindingPanel.siblings.length > 1
                    Image { anchors.centerIn: parent; source: "icons/grip.svg"; sourceSize: Qt.size(16,16) }
                    MouseArea {
                        anchors.fill: parent; preventStealing: true; cursorShape: Qt.SizeVerCursor
                        function destination(mouse) {
                            const y = mapToItem(panel, mouse.x, mouse.y).y
                            return panel.dragTarget(y, bindingPanel.binding)?.binding.id || ""
                        }
                        onPositionChanged: mouse => { if (pressed) panel.dropKey = destination(mouse) }
                        onReleased: mouse => { panel.dropKey = ""; panel.moveTo(bindingPanel.binding, destination(mouse)) }
                        onCanceled: panel.dropKey = ""
                    }
                }
                UiCheck { text: bindingPanel.binding.kind; checked: bindingPanel.binding.enabled; onClicked: bindingPanel.set("enabled",checked) }
                UiButton { visible:!!bindingPanel.binding.control || !!bindingPanel.binding.shrinkwrap; text: bindingPanel.controlName; flatStyle: true; Layout.fillWidth: true; onClicked: App.selection.select(bindingPanel.binding.shrinkwrap?.surface.target || bindingPanel.binding.control) }
            }
            Label { text: ({BASE:"Base piece · before guide bend", GEOMETRY:"Generated geometry", CURVE:"Guide curve", LATTICE:"Cage points"})[bindingPanel.binding.target.stage] || bindingPanel.binding.target.stage; color: Theme.muted; font.pixelSize: 10 }
            UiSection { title: "Binding settings"; expanded: false
            NumericSetting { propertyReference: ({target:panel.item.id,path:["deformers","@"+bindingPanel.binding.id,"strength"]}); visible:bindingPanel.binding.kind!=="SUBDIVISION"; label: "Strength"; value: bindingPanel.binding.strength; onEdited: value => bindingPanel.set("strength",value) }
            ShrinkwrapSettings { binding: bindingPanel.binding; visible: !!bindingPanel.binding.shrinkwrap }
            NumericSetting { propertyReference: ({target:panel.item.id,path:["deformers","@"+bindingPanel.binding.id,"subdivision"]}); visible:bindingPanel.binding.kind==="SUBDIVISION"; label:"Simple subdivision levels"; decimals:0; minimum:0; maximum:5; value:bindingPanel.binding.subdivision || 0; onEdited:value=>App.authoring.edit("modifier.update",{binding:bindingPanel.binding.id,levels:Math.round(value)}) }
            VectorSetting { propertyReference: ({target:panel.item.id,path:["deformers","@"+bindingPanel.binding.id,"displacement"]}); visible:bindingPanel.binding.kind==="DISPLACE"; length:true; label:"Local displacement"; values:bindingPanel.binding.displacement || [0,0,0]; onEdited:values=>App.authoring.edit("modifier.update",{binding:bindingPanel.binding.id,offset:values}) }
            ColumnLayout {
                visible: bindingPanel.binding.kind === "HOOK"; Layout.fillWidth: true
                UiCombo { enumLabels:true; Layout.fillWidth: true; model: ["NONE","CURVE","SMOOTH","SPHERE","ROOT","SHARP","LINEAR","CONSTANT","INVERSE_SQUARE"]; currentIndex: model.indexOf(bindingPanel.binding.falloff); onActivated: bindingPanel.set("falloff",currentText) }
                NumericSetting { propertyReference: ({target:panel.item.id,path:["deformers","@"+bindingPanel.binding.id,"radius"]}); length: true; label: "Falloff radius"; value: bindingPanel.binding.radius; onEdited: value => bindingPanel.set("radius",value) }
                UiCheck { text: "Uniform falloff"; checked: bindingPanel.binding.uniform; onClicked: bindingPanel.set("uniform",checked) }
                VectorSetting { propertyReference: ({target:panel.item.id,path:["deformers","@"+bindingPanel.binding.id,"center"]}); length: true; label: "Falloff center"; values: bindingPanel.binding.center; onEdited: values => App.authoring.edit("hook.recenter",{binding:bindingPanel.binding.id,center:values}) }
                ProfilePairs {
                    visible: bindingPanel.binding.falloff === "CURVE"
                    firstLabel: "Distance"; secondLabel: "Influence"; editHandles: true
                    values: bindingPanel.binding.custom; handles: bindingPanel.binding.custom_handles
                    samples: visible && bindingPanel.binding.custom ? App.authoring.falloffSamples(panel.item.id,bindingPanel.binding.id) : []
                    onEdited: values => bindingPanel.set("custom",values)
                    onHandlesEdited: handles => bindingPanel.set("custom_handles",handles)
                }
                UiField { visible: bindingPanel.binding.falloff === "CURVE"; Layout.fillWidth: true; placeholderText: "Falloff XY pairs"; text: bindingPanel.binding.custom.join(", "); onEditingFinished: bindingPanel.set("custom",text.split(",").map(Number)) }
                UiField { visible: bindingPanel.binding.falloff === "CURVE"; Layout.fillWidth: true; placeholderText: "AUTO / VECTOR / AUTO_CLAMPED per point"; text: bindingPanel.binding.custom_handles.join(", "); onEditingFinished: bindingPanel.set("custom_handles",text.trim()?text.split(",").map(s=>s.trim().toUpperCase()):[]) }
                UiCheck { visible: bindingPanel.binding.falloff === "CURVE"; text: "Extrapolate falloff ends"; checked: bindingPanel.binding.custom_extrapolate; onClicked: bindingPanel.set("custom_extrapolate",checked) }
                UiField { visible:panel.item.stable_geometry_members !== false; Layout.fillWidth: true; placeholderText: "Member indices (empty = none)"; text: bindingPanel.binding.indices.join(", "); onEditingFinished: bindingPanel.set("indices",text.trim()?text.split(",").map(Number):[]) }
                Flow {
                    Layout.fillWidth: true; spacing: 4
                    UiButton { visible:panel.item.stable_geometry_members !== false; text: "Assign selected"; onClicked: App.authoring.members(bindingPanel.binding.id,true) }
                    UiButton { visible:panel.item.stable_geometry_members !== false; text: "Select members"; onClicked: App.authoring.members(bindingPanel.binding.id,false) }
                    UiButton { text: "Reset"; onClicked: App.authoring.edit("hook.reset",{binding:bindingPanel.binding.id}) }
                }
            }
            UiCheck { visible:bindingPanel.binding.kind!=="SUBDIVISION"; text: "Invert weights"; checked: bindingPanel.binding.invert; onClicked: bindingPanel.set("invert",checked) }
            RowLayout {
                visible:bindingPanel.binding.kind!=="SUBDIVISION" && panel.item.stable_geometry_members !== false
                UiNumberField { id: selectedWeight; value: 1; live: false; minimum: 0; maximum: 1; Accessible.name: "Selected weight"; Layout.fillWidth: true; onEdited: number=>value=number }
                UiButton { text: "Set selected weight"; onClicked: App.authoring.weights(bindingPanel.binding.id,selectedWeight.value) }
            }
            WeightValues { visible:bindingPanel.binding.kind!=="SUBDIVISION" && panel.item.stable_geometry_members !== false; values: bindingPanel.binding.weights || []; bulkLabel: "Influence weights, comma separated"; onEdited: weights => bindingPanel.set("weights",weights) }
            RowLayout {
                UiButton { text: "Up"; enabled: bindingPanel.ordinal > 0; onClicked: panel.moveTo(bindingPanel.binding, bindingPanel.siblings[bindingPanel.ordinal-1].id) }
                UiButton { text: "Down"; enabled: bindingPanel.ordinal < bindingPanel.siblings.length-1; onClicked: panel.moveTo(bindingPanel.binding, bindingPanel.siblings[bindingPanel.ordinal+1].id) }
                UiButton { text: "Remove binding"; Layout.fillWidth: true; onClicked: App.authoring.edit("deformer.remove",{binding:bindingPanel.binding.id}) }
            }
            }
        }
    }
    UiSection {
        title: "Add deformer or modifier…"; expanded: false
        UiButton {
            text: "Lattice on base piece"; visible: !!panel.pieceId; Layout.fillWidth: true
            hint: "Shape this piece before the guide bends it"; onClicked: App.authoring.addBaseLattice(panel.pieceId)
        }
    RowLayout {
        UiButton { text: "Add Hook"; onClicked: App.authoring.addDeformer("HOOK"); Layout.fillWidth: true }
        UiButton { text: "Geometry lattice"; visible: !panel.item.is_control; onClicked: App.authoring.addDeformer("LATTICE"); Layout.fillWidth: true }
    }
    UiSection {
        title: "Add Shrinkwrap"; expanded: false; visible: !panel.item.is_control
        SurfaceSelector {
            onActivated: surface => App.authoring.edit("shrinkwrap.add", {target:{owner:panel.item.id},surface:{target:surface.id,role:surface.role}})
        }
    }
    RowLayout {
        visible: !panel.item.is_control
        UiButton { text:"Add Subdivision"; onClicked:App.authoring.edit("modifier.add",{entity:panel.item.id,kind:"SUBDIVISION"}) }
        UiButton { text:"Add Displacement"; onClicked:App.authoring.edit("modifier.add",{entity:panel.item.id,kind:"DISPLACE"}) }
    }
    }
}
