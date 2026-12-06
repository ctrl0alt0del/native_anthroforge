import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property var item
    required property bool topologyLocked
    readonly property var settings: item.thickness || {}
    readonly property string owner: item.id || ""
    Layout.fillWidth: true; spacing: Theme.gap
    onOwnerChanged: modes.choice = ""
    function set(key, value) {
        const args = {entity:item.id}
        args[key] = value
        App.authoring.edit("thickness.update", args)
    }
    UiButton {
        objectName: "shellAdd"; visible: !panel.item.thickness; text: "Add thickness"; enabled: !panel.topologyLocked
        onClicked: panel.set("thickness", .01)
    }
    EditorModes {
        id: modes; objectName: "shellMode"; visible: !!panel.item.thickness
        choices: [{name:"Shell",icon:"shell",hint:"Add thickness while keeping the source surface editable"}, {name:"Edges",icon:"shell-edge"},
                  {name:"Normals",icon:"normal"}, {name:"Weights",icon:"weights"}]
    }
    ColumnLayout {
        visible: !!panel.item.thickness && modes.current === "Shell"
        Layout.fillWidth: true; spacing: Theme.gap
        Pane {
            Layout.fillWidth: true; padding: Theme.gap
            background: Rectangle { color: Theme.field; radius: Theme.radius }
            contentItem: ColumnLayout {
                spacing: 0
                RowLayout {
                    Layout.fillWidth: true; spacing: 2
                    NumericSetting {
                        id: amount; length: true; label: "Thickness"; prominent: true
                        propertyReference: ({target:panel.owner,path:["thickness","thickness"]})
                        value: panel.settings.thickness ?? 0; onEdited: n => panel.set("thickness",n)
                    }
                    ToolIcon {
                        objectName: "shellEnabled"; text: panel.settings.enabled ? "Disable thickness" : "Enable thickness"
                        glyph: panel.settings.enabled ? "eye" : "eye-off"; implicitWidth: 28; enabled: !panel.topologyLocked
                        onClicked: panel.set("enabled", !panel.settings.enabled)
                    }
                    ToolIcon {
                        objectName: "shellRemove"; text: "Remove thickness"; glyph: "delete"; implicitWidth: 28
                        enabled: !panel.topologyLocked; onClicked: panel.set("remove",true)
                    }
                }
                ShellDiagram {
                    thickness: panel.settings.thickness ?? 0; offset: panel.settings.offset ?? 0
                    applied: !!panel.settings.enabled
                }
            }
        }
        NumericSetting {
            id: offset; label: "Offset"; minimum: -1; maximum: 1
            propertyReference: ({target:panel.owner,path:["thickness","offset"]})
            value: panel.settings.offset ?? 0; onEdited: n => panel.set("offset",n)
        }
        RowLayout {
            Layout.fillWidth: true; spacing: 2
            Repeater {
                model: panel.settings.thickness < 0 ? ["Outward","Centered","Inward"] : ["Inward","Centered","Outward"]
                UiButton {
                    required property int index
                    required property string modelData
                    objectName: "shellPreset" + modelData; text: modelData
                    Layout.fillWidth: true; flatStyle: true; enabled: offset.writable
                    checked: panel.settings.offset === index-1
                    onClicked: if (panel.settings.offset !== index-1) panel.set("offset", index-1)
                }
            }
        }
    }
    ColumnLayout {
        visible: !!panel.item.thickness && modes.current === "Edges"; Layout.fillWidth: true
        RowLayout {
            UiCheck { text: "Fill rim"; checked: !!panel.settings.rim; enabled: !panel.topologyLocked; onClicked: panel.set("rim",checked) }
            UiCheck { text: "Only rim"; checked: !!panel.settings.rim_only; enabled: !panel.topologyLocked; onClicked: panel.set("rim_only",checked) }
        }
        NumericSetting {
            propertyReference: ({target:panel.owner,path:["thickness","clamp"]}); label: "Clamp"; minimum: 0; maximum: 2
            value: panel.settings.clamp ?? 0; onEdited: n => panel.set("clamp", n)
        }
        UiCheck { text: "Angle clamp"; checked: !!panel.settings.angle_clamp; onClicked: panel.set("angle_clamp",checked) }
    }
    ColumnLayout {
        visible: !!panel.item.thickness && modes.current === "Normals"; Layout.fillWidth: true
        UiCheck { text: "Even thickness"; checked: !!panel.settings.even; onClicked: panel.set("even",checked) }
        UiCheck { text: "High quality normals"; checked: !!panel.settings.high_quality_normals; onClicked: panel.set("high_quality_normals",checked) }
        UiCheck { text: "Flip normals"; checked: !!panel.settings.flip; enabled: !panel.topologyLocked; onClicked: panel.set("flip",checked) }
    }
    ColumnLayout {
        visible: !!panel.item.thickness && modes.current === "Weights"; Layout.fillWidth: true
        NumericSetting {
            propertyReference: ({target:panel.owner,path:["thickness","minimum"]})
            label: "Minimum weight factor"; minimum: 0; maximum: 1
            value: panel.settings.minimum ?? 0; onEdited: n => panel.set("minimum",n)
        }
        UiCheck { text: "Invert weights"; checked: !!panel.settings.invert; onClicked: panel.set("invert",checked) }
        WeightValues {
            visible: panel.item.stable_geometry_members !== false; values: panel.settings.weights || []
            bulkLabel: "Vertex weights, comma separated"; onEdited: weights => panel.set("weights",weights)
        }
    }
}
