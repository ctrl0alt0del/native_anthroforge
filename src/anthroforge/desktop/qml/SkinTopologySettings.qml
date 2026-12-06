import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: editor
    required property var settings
    signal edited(string key, var value)
    Layout.fillWidth:true
    function focusCount() { quadCount.focusValue() }
    UiCombo {
        objectName:"skinBackend"; Layout.fillWidth:true; textRole:"label"; valueRole:"id"
        model:[{id:"QUADWILD",label:"QuadWild · Muscle FLOW + Paths"},{id:"INSTANT",label:"Instant Meshes"}]
        currentIndex:indexOfValue(editor.settings?.backend || "QUADWILD")
        hint:"Algorithm used to create the skin's quad mesh."
        onActivated:editor.edited("backend",currentValue)
    }
    NumericSetting { id:quadCount; objectName:"skinQuadCount"; label:"Document target quads"; minimum:1000; maximum:500000; decimals:0; value:editor.settings?.target_quads || 8100; onEdited:value=>editor.edited("target_quads",value) }
    RowLayout {
        Layout.fillWidth: true; spacing: Theme.gap
        Label { text:"Refinement"; color:Theme.muted; Layout.preferredWidth: 72 }
        UiCombo {
            objectName:"skinRefinement"; Layout.fillWidth:true; enumLabels:true; model:["NONE","MUSCLE_PROXIMITY"]
            currentIndex:model.indexOf(editor.settings?.refinement)
            hint:"Add mesh detail near muscles."
            onActivated:editor.edited("refinement",currentText)
        }
    }
    RowLayout {
        Layout.fillWidth: true; spacing: Theme.gap
        Label { text:"Symmetry"; color:Theme.muted; Layout.preferredWidth: 72 }
        UiCombo {
            objectName:"skinSymmetry"; Layout.fillWidth:true; enumLabels:true; model:["NONE","X","Y","Z","CUSTOM"]
            currentIndex:model.indexOf(editor.settings?.symmetry)
            hint:"Symmetry plane for quad topology."
            onActivated:editor.edited("symmetry",currentText)
        }
    }
    Repeater {
        model: editor.settings?.symmetry === "CUSTOM" ? ["plane_origin","plane_normal"] : []
        VectorSetting {
            required property string modelData
            fieldNamePrefix: "skin_"+modelData
            label: modelData === "plane_origin" ? "Plane origin" : "Plane normal"
            length: modelData === "plane_origin"; minimum: -1000000; maximum: 1000000
            values: editor.settings?.[modelData] || [0,0,0]
            onEdited: v => editor.edited(modelData,v)
        }
    }
}
