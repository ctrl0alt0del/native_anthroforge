import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiScrollView {
    id: panel
    required property var editor
    readonly property int page: editor.page
    readonly property var s: editor.s
    readonly property var mesh: editor.mesh
    readonly property var opts: editor.opts
    readonly property var service: editor.service
    paneInset: Theme.inset
    topPadding: Theme.sectionGap
    bottomPadding: Theme.inset
    contentWidth: availableWidth
    onPageChanged: if (contentItem) contentItem.contentY = 0
    component Note: Label {
        Layout.fillWidth: true
        color: Theme.muted
        wrapMode: Text.Wrap
    }
    component Caption: Note { color: Theme.text; font.weight: Font.DemiBold; Layout.topMargin: Theme.gap }
    component Wide: UiButton { Layout.fillWidth: true }
    ColumnLayout {
        width: panel.availableWidth
        spacing: Theme.gap
        enabled: !editor.busy
        Note {
            text: ["Choose a component","Position the mesh","Define the footprint","Set elevation",
                   "Match the profile","Guide topology","Adjust proportions","Review Tissue"][panel.page]
            color: Theme.text; font.pixelSize: 19; font.weight: Font.DemiBold
        }
        ColumnLayout {
            visible: panel.page === 0
            Layout.fillWidth: true
            Caption { text: "Mesh component" }
            UiCombo {
                id: part
                Layout.fillWidth: true
                model: (panel.mesh.counts || []).map((n,i) => "Piece " + (i+1) + "   ·   " + n.toLocaleString() + " faces")
                currentIndex: panel.mesh.chosen_parts?.[0] ?? 0
                onActivated: App.meshFit.run("mesh_import.choose", {parts:[currentIndex],repair:repair.checked})
            }
            Caption { text: "Guide checkpoint" }
            UiCombo {
                id: checkpoint
                Layout.fillWidth: true
                model: (panel.s.checkpoints || []).map((r,i) => "G"+i+"   ·   "+r.label)
                currentIndex: (panel.s.checkpoints || []).findIndex(r => r.id === panel.mesh.target)
            }
            CheckBox {
                id: repair
                text: "Repair non-manifold seams"
                checked: !!panel.mesh.repair
                onClicked: App.meshFit.run("mesh_import.choose", {parts:[part.currentIndex],repair:checked})
            }
            Wide {
                objectName: "studioPrepare"
                text: panel.mesh.ready ? "Rebuild controls" : "Prepare mesh"
                primary: !panel.mesh.ready
                enabled: checkpoint.currentIndex >= 0 && part.currentIndex >= 0
                onClicked: App.meshFit.run("mesh_import.prepare", {parts:[part.currentIndex],repair:repair.checked,
                    checkpoint_id:panel.s.checkpoints[checkpoint.currentIndex].id})
            }
            Note { text: panel.mesh.review || (panel.mesh.ready ? panel.mesh.controls + " placement controls" : "Prepare one connected part to continue.") }
        }
        ColumnLayout {
            visible: panel.page === 1
            Layout.fillWidth: true
            Note { text: "Use the original pose for a mesh already aligned to this skeleton." }
            Wide {
                text: "Find earliest single outline"
                onClicked: App.meshFit.run("studio.suggest", {original:!!panel.opts.original})
                hint: "Try the current checkpoints in order with a fresh placement."
            }
            Note { visible: !!panel.mesh.review; text: panel.mesh.review || "" }
            Wide {
                text: "Keep imported pose"
                checked: !!panel.opts.original
                onClicked: panel.service.change("original",!checked)
            }
            Wide {
                text: "Dock to guide"
                checked: !!panel.mesh.docked && !panel.opts.original
                onClicked: {
                    panel.service.change("original",false)
                    App.meshFit.run("mesh_fit.edit",{action:"dock"})
                }
            }
            RowLayout {
                enabled: !panel.opts.original
                UiButton {
                    Layout.fillWidth: true
                    text: "Move mesh"
                    checked: editor.tool === "Move"
                    onClicked: editor.tool = checked ? "Orbit" : "Move"
                }
                UiButton {
                    Layout.fillWidth: true
                    text: "Move control"
                    enabled: !!panel.mesh.docked
                    checked: editor.tool === "Control"
                    onClicked: editor.tool = checked ? "Orbit" : "Control"
                }
            }
            Note {
                visible: ["Move","Control"].includes(editor.tool)
                text: editor.tool === "Move" ? "Click a location on the guide, then dock again." :
                      "Choose a numbered control and click the guide to reposition it."
            }
            RowLayout {
                enabled: !panel.opts.original
                Repeater {
                    model: [-15,15]
                    UiButton {
                        required property int modelData
                        Layout.fillWidth: true
                        text: "Rotate " + modelData + "°"
                        onClicked: App.meshFit.run("mesh_fit.edit",{action:"transform",heading:modelData*Math.PI/180})
                    }
                }
            }
            StudioAmount {
                label: "Scale"; from: .25; to: 2
                amount: panel.mesh.scale || 1
                enabled: !panel.opts.original
                onChosen: value => App.meshFit.run("mesh_fit.edit",{action:"transform", scale:value})
            }
            Wide {
                text: "Flip orientation"
                enabled: !panel.opts.original
                onClicked: App.meshFit.run("mesh_fit.edit",{action:"transform",flip:true})
            }
            CheckBox {
                text: "Reflect with the project"
                checked: !!panel.mesh.mirror
                onClicked: App.meshFit.run("mesh_fit.edit",{action:"mirror",value:checked})
            }
            Note { text: "Changing scale or orientation requires docking again." }
        }
        ColumnLayout {
            visible: panel.page === 2
            Layout.fillWidth: true
            Caption { text: "Outline source" }
            UiCombo {
                Layout.fillWidth: true
                model: ["Automatic outline","Directional projection"].concat((panel.s.saved || []).map(r => r.label))
                currentIndex: panel.opts.projection ? 1 : panel.opts.saved ? 2+(panel.s.saved || []).findIndex(r => r.id === panel.opts.saved) : 0
                onActivated: index => {
                    panel.service.change("saved",index > 1 ? panel.s.saved[index-2].id : "")
                    panel.service.change("projection",index === 1 ? {axis:[0,1,0],reach:40} : null)
                    panel.service.change("wholeFaces",false)
                    panel.service.change("strokes",[])
                }
            }
            StudioFill { editor: panel.editor; Layout.fillWidth: true }
            ColumnLayout {
                Layout.fillWidth: true
                visible: !!panel.opts.projection
                Caption { text: "Projection axis" }
                RowLayout {
                    Repeater {
                        model: ["X","Y","Z"]
                        TextField {
                            required property int index
                            required property string modelData
                            Layout.fillWidth: true; Layout.preferredWidth: 70
                            Accessible.name: modelData
                            text: panel.opts.projection?.axis?.[index] ?? 0
                            validator: DoubleValidator { bottom: -1; top: 1; locale: "C" }
                            onEditingFinished: {
                                const v = panel.opts.projection.axis.slice()
                                v[index] = Number(text)
                                editor.field("projection","axis",v)
                            }
                        }
                    }
                }
                StudioAmount {
                    label: "Reach"; suffix: "mm"; from: 1; to: 150; scale: 1
                    amount: panel.opts.projection?.reach ?? 40
                    onChosen: value => editor.field("projection","reach",value)
                }
            }
            CheckBox {
                visible: !panel.opts.projection
                text: "Convert outline to guide faces for painting"
                checked: !!panel.opts.wholeFaces
                onClicked: {
                    panel.service.change("wholeFaces",checked)
                    panel.service.change("strokes",[])
                    panel.service.run("footprint")
                }
            }
            ColumnLayout {
                visible: !!panel.opts.wholeFaces || !!panel.opts.projection
                Layout.fillWidth: true
                RowLayout {
                    Repeater {
                        model: ["Orbit","Add","Erase","Close"]
                        UiButton {
                            required property string modelData
                            Layout.fillWidth: true
                            text: modelData; checked: editor.tool === text
                            onClicked: editor.tool = text
                        }
                    }
                }
                Note { visible: editor.tool === "Close"; text: "Pick both boundary vertices across the notch." }
            }
            Note { text: (panel.s.vertices || 0) + " footprint vertices" }
        }
        ColumnLayout {
            Layout.fillWidth: true
            visible: panel.page === 3
            Note { text: "Select a point on the base. Turn the wheel to move it along the local normal." }
            Wide { text: "Edit lift"; checked: editor.tool === "Lift"; onClicked: editor.tool = checked ? "Orbit" : "Lift" }
            CheckBox { text: "Unlock tangent drag"; checked: editor.unlocked; onClicked: editor.unlocked = checked }
            StudioAmount {
                label: "Smoothing"; amount: panel.opts.elevation?.smooth ?? 1
                from: 0; to: 4; onChosen: value => editor.field("elevation","smooth",value)
            }
            CheckBox { text: "Soften projection"; checked: !!panel.opts.soften; onClicked: panel.service.change("soften",checked) }
            Wide { text: "Clear lifts"; onClicked: editor.field("elevation","handles",[]) }
        }
        StudioAmount {
            visible: ["Add","Erase","Lift"].includes(editor.tool)
            label: "Radius"; amount: editor.radius; scale: 1; suffix: "mm"; from: 1; to: editor.tool === "Lift" ? 150 : 50
            onChosen: value => editor.radius = value
        }
        ColumnLayout {
            visible: panel.page === 4
            Layout.fillWidth: true
            Caption { text: "Construction preset" }
            UiCombo {
                Layout.fillWidth: true
                model: ["Best full-mesh match"].concat((panel.s.presets || []).map(r => r[0].split("_").join(" ")+" · "+r[1]))
                currentIndex: !panel.opts.preset ? 0 : 1+(panel.s.presets || []).findIndex(r => r[0] === panel.opts.preset[0] && r[1] === panel.opts.preset[1])
                onActivated: i => panel.service.change("preset",i ? panel.s.presets[i-1].slice(0,2) : null)
            }
            StudioAmount {
                label: "Measured detail"; amount: panel.opts.construction?.detail ?? 0
                onChosen: value => editor.field("construction","detail",value)
            }
            StudioAmount {
                label: "Boundary fairing"; amount: panel.opts.construction?.fair ?? .5; to: 2
                onChosen: value => editor.field("construction","fair",value)
            }
            CheckBox { text: "Simplify for scoring"; checked: panel.opts.reduce ?? true; onClicked: panel.service.change("reduce",checked) }
            CheckBox { text: "Lift clear of earlier bones"; checked: panel.opts.clearance ?? true; onClicked: panel.service.change("clearance",checked) }
            Note { text: (panel.s.working_faces || 0) + " working faces   ·   " + (panel.s.changes || 0) + " changed ray counts" }
        }
        Repeater {
            model: panel.page === 7 ? (panel.s.recovered || []) : []
            Note {
                required property var modelData
                text: modelData.source + " · " + modelData.method + " · " + modelData.peers + " Tissue(s)"
            }
        }
        StudioDirections { editor: panel.editor; visible: panel.page === 5 }
        StudioShape {
            visible: panel.page === 4 || panel.page === 6
            construction: panel.page === 4
            values: panel.editor.opts.morphology || ({})
            onEdited: changes => panel.editor.service.change("morphology", Object.assign({},values,changes))
        }
        ColumnLayout {
            Layout.fillWidth: true
            visible: panel.page === 7 || panel.page === 4
            Caption { text: panel.s.mode ? panel.s.mode.split("_").join(" ")+" · "+panel.s.preset : "Measurement pending" }
            Note { text: "Neutral fit, p95   " + Number(panel.s.p95 || 0).toFixed(2) + " mm" }
            Note { text: "Maximum clearance lift   " + Number(panel.s.lift || 0).toFixed(2) + " mm" }
            Note {
                visible: panel.page === 7
                color: panel.s.valid ? Theme.success : Theme.accent
                text: panel.s.valid ? "Shell, earlier bones and outer guide passed." : "Run validation before creating Tissue."
            }
        }
        Wide {
            visible: panel.page >= 2 && panel.page < 7
            text: "Update preview"
            onClicked: panel.service.run(editor.runs[panel.page])
        }
    }
}
