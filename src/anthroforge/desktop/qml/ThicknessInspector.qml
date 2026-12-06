import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiSection {
    id: panel
    property var item: ({})
    property bool topologyLocked: false
    readonly property var settings: item.thickness || {}
    title: "Thickness"; expanded: !!item.thickness
    hint: "Simple Solidify adds thickness while keeping the surface editable."
    function set(key,value) { const args={entity:item.id}; args[key]=value; App.authoring.edit("thickness.update",args); }
    UiButton { visible: !panel.item.thickness; text: "Add thickness"; enabled: !panel.topologyLocked; Layout.fillWidth: true; onClicked: panel.set("thickness",.01) }
    ColumnLayout {
        visible: !!panel.item.thickness; Layout.fillWidth: true
        UiCheck { text: "Enabled"; checked: panel.settings.enabled || false; enabled: !panel.topologyLocked; onClicked: panel.set("enabled",checked) }
        NumericSetting { propertyReference: ({target:panel.item.id,path:["thickness","thickness"]}); length: true; label: "Thickness"; value: panel.settings.thickness || 0; onEdited: value => panel.set("thickness",value) }
        NumericSetting { propertyReference: ({target:panel.item.id,path:["thickness","offset"]}); label: "Offset · −1 to 1"; value: panel.settings.offset || 0; onEdited: value => panel.set("offset",value) }
        UiSection { title: "Rim and normals"; expanded: false
        UiCheck { text: "Fill rim"; checked: panel.settings.rim || false; enabled: !panel.topologyLocked; onClicked: panel.set("rim",checked) }
        UiCheck { text: "Only rim"; checked: panel.settings.rim_only || false; enabled: !panel.topologyLocked; onClicked: panel.set("rim_only",checked) }
        UiCheck { text: "Even thickness"; checked: panel.settings.even || false; onClicked: panel.set("even",checked) }
        UiCheck { text: "High quality normals"; checked: panel.settings.high_quality_normals || false; onClicked: panel.set("high_quality_normals",checked) }
        UiCheck { text: "Flip normals"; checked: panel.settings.flip || false; enabled: !panel.topologyLocked; onClicked: panel.set("flip",checked) }
        NumericSetting { propertyReference: ({target:panel.item.id,path:["thickness","clamp"]}); label: "Clamp"; value: panel.settings.clamp || 0; onEdited: value => panel.set("clamp",value) }
        UiCheck { text: "Angle clamp"; checked: panel.settings.angle_clamp || false; onClicked: panel.set("angle_clamp",checked) }
        }
        UiSection { title: "Vertex weights"; expanded: false
        NumericSetting { propertyReference: ({target:panel.item.id,path:["thickness","minimum"]}); label: "Minimum weighted thickness"; value: panel.settings.minimum || 0; onEdited: value => panel.set("minimum",value) }
        UiCheck { text: "Invert weights"; checked: panel.settings.invert || false; onClicked: panel.set("invert",checked) }
        WeightValues { visible:panel.item.stable_geometry_members !== false; values: panel.settings.weights || []; bulkLabel: "Vertex weights, comma separated"; onEdited: weights => panel.set("weights",weights) }
        }
        UiButton { text: "Remove thickness"; enabled: !panel.topologyLocked; Layout.fillWidth: true; onClicked: App.authoring.edit("thickness.update",{entity:panel.item.id,remove:true}) }
    }
}
