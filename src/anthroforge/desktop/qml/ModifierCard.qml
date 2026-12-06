import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Pane {
    id: card
    required property var binding
    required property var stack
    readonly property bool expanded: stack.activeBinding === binding.id
    readonly property var siblings: (stack.item.deformers || []).filter(row => stack.sameTarget(row.target, binding.target))
    readonly property int ordinal: siblings.findIndex(row => row.id === binding.id)
    readonly property string typeName: ({HOOK:"Hook",LATTICE:"Lattice",SHRINKWRAP:"Shrinkwrap",SUBDIVISION:"Subdivision",DISPLACE:"Displacement"})[binding.kind] || DisplayNames.label(binding.kind)
    readonly property string typeIcon: ({HOOK:"target",LATTICE:"grid",SHRINKWRAP:"projection",SUBDIVISION:"mesh",DISPLACE:"move"})[binding.kind] || "sliders"
    readonly property string targetId: binding.shrinkwrap?.surface?.target || binding.control || ""
    readonly property string targetName: targetId ? App.selection.objectRecord(targetId).name || "Missing target" : ""
    readonly property string scopeName: ({BASE:"Base before guide bend", GEOMETRY:"Generated geometry", CURVE:"Guide curve", LATTICE:"Cage points"})[binding.target.stage] || binding.target.stage
    objectName: "modifierCard_" + binding.id
    Layout.fillWidth: true; padding: 0
    function set(key,value) {
        const args = {binding: binding.id}
        args[key] = value
        App.authoring.edit("deformer.update", args)
    }
    background: Rectangle {
        color: Theme.field; radius: Theme.radius; border.color: card.stack.dropKey === card.binding.id ? Theme.accent : Theme.border
    }
    contentItem: ColumnLayout {
        spacing: 0
        Rectangle {
            Layout.fillWidth: true; implicitHeight: Math.max(47, heading.implicitHeight + 12); color: card.expanded ? Theme.header : Theme.chrome; radius: Theme.radius
            RowLayout {
                anchors.fill: parent; anchors.leftMargin: 4; anchors.rightMargin: 4; spacing: 2
                ToolIcon {
                    objectName: "expandModifier_" + card.binding.id; text: (card.expanded ? "Collapse " : "Expand ") + card.typeName
                    implicitWidth: 26; glyph: "chevron-down"; rotation: card.expanded ? 0 : -90
                    onClicked: card.stack.opened = card.expanded ? "" : card.binding.id
                }
                ToolIcon {
                    visible: !!card.targetId; objectName: "showModifierTarget_" + card.binding.id
                    glyph: card.typeIcon; implicitWidth: 25; text: "Select " + card.targetName
                    onClicked: App.selection.select(card.targetId)
                }
                Image { visible: !card.targetId; source: "icons/" + card.typeIcon + ".svg"; sourceSize: Qt.size(16,16); opacity: card.binding.enabled ? 1 : 0.5 }
                ColumnLayout {
                    id: heading
                    Layout.fillWidth: true; Layout.leftMargin: 4; spacing: 2
                    Label {
                        Layout.fillWidth: true; text: card.binding.control ? card.targetName : card.typeName
                        color: card.binding.enabled ? Theme.text : Theme.muted
                        font.weight: Font.DemiBold; wrapMode: Text.WordWrap
                    }
                    Label {
                        Layout.fillWidth: true; color: Theme.muted; font.pixelSize: 11; wrapMode: Text.WordWrap
                        text: (card.binding.control && card.targetName !== card.typeName ? card.typeName + " · " : "") + card.scopeName
                    }
                    TapHandler { onTapped: card.stack.opened = card.expanded ? "" : card.binding.id }
                }
                ToolIcon {
                    objectName: "enableModifier_" + card.binding.id; implicitWidth: 27
                    text: (card.binding.enabled ? "Disable " : "Enable ") + card.typeName
                    glyph: card.binding.enabled ? "eye" : "eye-off"
                    onClicked: card.set("enabled", !card.binding.enabled)
                }
                ToolIcon {
                    text: "Modifier actions"; objectName: "modifierActions_" + card.binding.id; glyph: "more"; implicitWidth: 26
                    onClicked: actions.open()
                    UiMenu {
                        id: actions; y: parent.height
                        UiMenuItem { text: "Move earlier"; enabled: card.ordinal > 0; onTriggered: card.stack.moveTo(card.binding,card.siblings[card.ordinal-1].id) }
                        UiMenuItem { text: "Move later"; enabled: card.ordinal < card.siblings.length-1; onTriggered: card.stack.moveTo(card.binding,card.siblings[card.ordinal+1].id) }
                        UiMenuItem { text: "Remove binding"; onTriggered: App.authoring.edit("deformer.remove",{binding:card.binding.id}) }
                    }
                }
                Item {
                    id: grip
                    Layout.preferredWidth: 16; Layout.preferredHeight: 24
                    visible: card.siblings.length > 1
                    Image { anchors.centerIn: parent; source: "icons/grip.svg"; sourceSize: Qt.size(16,16) }
                    MouseArea {
                        anchors.fill: parent; preventStealing: true; cursorShape: Qt.SizeVerCursor
                        function destination(mouse) {
                            const y = mapToItem(card.stack, mouse.x, mouse.y).y
                            return card.stack.dragTarget(y, card.binding)?.binding.id || ""
                        }
                        onPositionChanged: mouse => { if (pressed) card.stack.dropKey = destination(mouse) }
                        onReleased: mouse => { card.stack.dropKey = ""; card.stack.moveTo(card.binding, destination(mouse)) }
                        onCanceled: card.stack.dropKey = ""
                    }
                }
            }
        }
        ColumnLayout {
            visible: card.expanded; Layout.fillWidth: true; Layout.leftMargin: Theme.inset; Layout.rightMargin: Theme.inset
            Layout.topMargin: Theme.gap; Layout.bottomMargin: Theme.inset; spacing: Theme.gap
            EditorModes {
                id: sections; objectName: "modifierModes_" + card.binding.id
                visible: choices.length > 1
                choices: card.binding.kind === "HOOK" ? [{name:"Strength",icon:"sliders"},{name:"Falloff",icon:"falloff"},{name:"Members",icon:"target"},{name:"Weights",icon:"weights"}].concat(card.binding.falloff === "CURVE" ? [{name:"Curve",icon:"curve-points"}] : [])
                       : card.binding.kind === "SUBDIVISION" ? [{name:"Settings",icon:"sliders"}]
                       : [{name:"Settings",icon:"sliders"},{name:"Weights",icon:"weights"}]
            }
            NumericSetting { propertyReference: ({target:card.stack.item.id,path:["deformers","@"+card.binding.id,"strength"]}); visible:["Strength","Settings"].includes(sections.current) && card.binding.kind!=="SUBDIVISION"; label: "Strength"; value: card.binding.strength; onEdited: value => card.set("strength",value) }
            ShrinkwrapSettings { binding: card.binding; visible: sections.current === "Settings" && !!card.binding.shrinkwrap }
            NumericSetting { propertyReference: ({target:card.stack.item.id,path:["deformers","@"+card.binding.id,"subdivision"]}); visible:card.binding.kind==="SUBDIVISION"; label:"Simple subdivision levels"; decimals:0; minimum:0; maximum:5; value:card.binding.subdivision || 0; onEdited:value=>App.authoring.edit("modifier.update",{binding:card.binding.id,levels:Math.round(value)}) }
            VectorSetting { propertyReference: ({target:card.stack.item.id,path:["deformers","@"+card.binding.id,"displacement"]}); visible:sections.current === "Settings" && card.binding.kind==="DISPLACE"; length:true; label:"Local displacement"; values:card.binding.displacement || [0,0,0]; onEdited:values=>App.authoring.edit("modifier.update",{binding:card.binding.id,offset:values}) }
            UiSection {
                title: "Falloff"; inlineContent: true; visible: sections.current === "Falloff"; Layout.fillWidth: true
                UiCombo { enumLabels:true; Layout.fillWidth: true; model: ["NONE","CURVE","SMOOTH","SPHERE","ROOT","SHARP","LINEAR","CONSTANT","INVERSE_SQUARE"]; currentIndex: model.indexOf(card.binding.falloff); onActivated: card.set("falloff",currentText) }
                NumericSetting { propertyReference: ({target:card.stack.item.id,path:["deformers","@"+card.binding.id,"radius"]}); length: true; label: "Falloff radius"; value: card.binding.radius; onEdited: value => card.set("radius",value) }
                UiCheck { text: "Uniform falloff"; checked: card.binding.uniform; onClicked: card.set("uniform",checked) }
                VectorSetting { propertyReference: ({target:card.stack.item.id,path:["deformers","@"+card.binding.id,"center"]}); length: true; label: "Falloff center"; values: card.binding.center; onEdited: values => App.authoring.edit("hook.recenter",{binding:card.binding.id,center:values}) }
            }
            UiSection {
                title: "Custom falloff curve"; visible: sections.current === "Curve"; inlineContent: true
                ProfilePairs {
                    firstLabel: "Distance"; secondLabel: "Influence"; editHandles: true
                    values: card.binding.custom; handles: card.binding.custom_handles
                    samples: visible && card.binding.custom ? App.authoring.falloffSamples(card.stack.item.id,card.binding.id) : []
                    onEdited: values => card.set("custom",values)
                    onHandlesEdited: handles => card.set("custom_handles",handles)
                }
                UiSection {
                    title: "Exact values"; expanded: false
                    UiField { Layout.fillWidth: true; placeholderText: "Falloff XY pairs"; text: card.binding.custom.join(", "); onEditingFinished: card.set("custom",text.split(",").map(Number)) }
                    UiField { Layout.fillWidth: true; placeholderText: "AUTO / VECTOR / AUTO_CLAMPED per point"; text: card.binding.custom_handles.join(", "); onEditingFinished: card.set("custom_handles",text.trim()?text.split(",").map(s=>s.trim().toUpperCase()):[]) }
                }
                UiCheck { visible: card.binding.falloff === "CURVE"; text: "Extrapolate falloff ends"; checked: card.binding.custom_extrapolate; onClicked: card.set("custom_extrapolate",checked) }
            }
            UiSection {
                title: "Hook members"; inlineContent: true; visible: sections.current === "Members"
                UiField { visible:card.stack.item.stable_geometry_members !== false; Layout.fillWidth: true; placeholderText: "Member indices (empty = none)"; text: card.binding.indices.join(", "); onEditingFinished: card.set("indices",text.trim()?text.split(",").map(Number):[]) }
                Flow {
                    Layout.fillWidth: true; spacing: 4
                    UiButton { visible:card.stack.item.stable_geometry_members !== false; text: "Assign selected"; onClicked: App.authoring.members(card.binding.id,true) }
                    UiButton { visible:card.stack.item.stable_geometry_members !== false; text: "Select members"; onClicked: App.authoring.members(card.binding.id,false) }
                    UiButton { text: "Reset"; onClicked: App.authoring.edit("hook.reset",{binding:card.binding.id}) }
                }
            }
            UiSection {
                title: "Influence weights"; inlineContent: true; visible: sections.current === "Weights"
                UiCheck { visible:card.binding.kind!=="SUBDIVISION"; text: "Invert weights"; checked: card.binding.invert; onClicked: card.set("invert",checked) }
                RowLayout {
                    visible:card.binding.kind!=="SUBDIVISION" && card.stack.item.stable_geometry_members !== false
                    UiNumberField { id: selectedWeight; value: 1; live: false; minimum: 0; maximum: 1; Accessible.name: "Selected weight"; Layout.fillWidth: true; onEdited: number=>value=number }
                    UiButton { text: "Set selected weight"; onClicked: App.authoring.weights(card.binding.id,selectedWeight.value) }
                }
                WeightValues { visible:card.binding.kind!=="SUBDIVISION" && card.stack.item.stable_geometry_members !== false; values: card.binding.weights || []; bulkLabel: "Influence weights, comma separated"; onEdited: weights => card.set("weights",weights) }
            }
        }
    }
}
