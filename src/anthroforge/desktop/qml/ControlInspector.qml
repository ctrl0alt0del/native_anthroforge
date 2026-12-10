import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// A hook's inspector pages: its local transform, and its effect, follow and bound elements.
ColumnLayout {
    id: panel
    required property string page
    signal deleteRequested(string entity)
    readonly property var item: App.authoring.state
    Layout.fillWidth: true; spacing: 10
    UiSection { inlineContent: true; title: "Local transform"; visible: panel.page === "Transform"
        Repeater {
            model: ["Position", "Rotation · °", "Scale"]
            VectorSetting { propertyReference: ({target:panel.item.id,path:["transform",["position","rotation","scale"][index]]}); required property int index; required property string modelData; label: modelData; length: index === 0; values: (panel.item.trs || [0,0,0,0,0,0,1,1,1]).slice(index*3,index*3+3)
                onEdited: values => { const trs=(panel.item.trs || [0,0,0,0,0,0,1,1,1]).slice(); for(let i=0;i<3;i++) trs[index*3+i]=values[i]; App.authoring.edit("control.transform",{control:panel.item.id,values:trs}); } }
        }
    }
    HookInspector { item: panel.item; visible: panel.page === "Bindings" }
}
