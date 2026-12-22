import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiScrollView {
    id: panel
    objectName: "meshFitInspector"
    paneInset: Theme.inset; topPadding: Theme.gap; bottomPadding: Theme.inset
    contentWidth: availableWidth
    readonly property var s: App.meshFit.state
    readonly property var regions: s.regions || []
    readonly property bool reviewing: regions.length > 0
    readonly property var parts: s.chosen_parts || []
    readonly property bool allParts: !!s.all_parts
    property string key: s.id || ""
    onKeyChanged: {
        if (contentItem) contentItem.contentY = 0
    }
    function choose(parts, repair) {
        App.meshFit.run("mesh_import.choose", {parts:parts, repair:repair})
    }
    function edit(action, options) {
        App.meshFit.run("mesh_fit.edit", Object.assign({action:action}, options || {}))
    }
    function toggle(values, index) {
        return values.includes(index) ? values.filter(i => i !== index) : values.concat(index)
    }
    component Note: Label {
        Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted; visible: !!text
    }
    component Action: UiButton {
        Layout.fillWidth: true
        enabled: !panel.s.busy && !App.runtime.state.waiting
    }
    ColumnLayout {
        width: panel.availableWidth; spacing: Theme.gap
        Note {
            text: !panel.s.ready ? "Choose parts" : panel.reviewing ? "Review outline" :
                  panel.s.docked ? "Adjust fit" : "Place mesh"
            font.weight: Font.DemiBold; font.pixelSize: 15; color: Theme.text
        }
        Note { text: "Checkpoint · " + (panel.s.labelTarget || "") }
        Action {
            objectName: "openVcpStudio"
            text: "Open VCP Studio…"
            primary: true
            onClicked: App.meshFit.studio.show(true)
        }
        Note { text: panel.s.error || panel.s.review || ""; color: Theme.accent }
        Note {
            visible: !!panel.s.ready && !!panel.s.source_pending
            text: "The preview uses the previous parts. Reset placement to apply your choices or revert them."
            color: Theme.accent
        }
        Action {
            visible: !!panel.s.ready && !!panel.s.source_pending
            text: "Revert source changes"
            onClicked: panel.choose(panel.s.parts, panel.s.applied_repair)
        }
        Action {
            visible: !!panel.s.busy; enabled: true; text: "Cancel · " + (panel.s.label || "")
            onClicked: App.meshFit.run("mesh_fit.cancel", {})
        }
        Action {
            visible: !panel.s.current && !!panel.s.ready
            text: "Recover placement"; primary: true
            onClicked: App.meshFit.run("mesh_fit.recover", {})
        }
        UiSection {
            title: "Source parts"; inlineContent: !panel.s.ready
            expanded: !panel.s.ready
            Note { text: panel.s.removed ? panel.s.removed + " unusable triangles removed." : "" }
            Note { text: panel.s.filled ? panel.s.filled + " openings repaired." : "" }
            Repeater {
                model: panel.s.counts || []
                UiCheck {
                    required property int index
                    required property var modelData
                    visible: index < 3 || checked || panel.allParts
                    Layout.fillWidth: true
                    text: "Part " + (index + 1) + " · " + modelData.toLocaleString() + " faces"
                    checked: panel.parts.includes(index)
                    enabled: !panel.s.busy
                    onClicked: panel.choose(panel.toggle(panel.parts, index), !!panel.s.repair)
                }
            }
            Action {
                visible: (panel.s.counts || []).length > 3; flatStyle: true
                text: panel.allParts ? "Show fewer parts" : "Show all " + (panel.s.counts || []).length + " parts"
                onClicked: App.meshFit.option("parts", panel.allParts ? "few" : "all")
            }
            UiCheck {
                id: repair; text: "Allow repair"; hint: "Separate seams, weld close points and fill small openings"
                enabled: !panel.s.busy; checked: !!panel.s.repair
                onClicked: panel.choose(panel.parts, checked)
            }
            Note { text: repair.checked ? "Repair can separate touching parts, weld nearby points and fill small openings." : "" }
            Action {
                objectName: "meshFitPrepare"
                text: panel.s.ready ? "Reset placement" : "Prepare mesh"
                primary: !panel.s.ready; enabled: !!panel.parts.length && !panel.s.busy
                onClicked: App.meshFit.run("mesh_import.prepare", {parts:panel.parts, repair:repair.checked,
                      checkpoint_id:panel.s.current ? panel.s.target : App.skinPanel.state.guides.active})
            }
        }
        ColumnLayout {
            visible: !!panel.s.current && !!panel.s.ready
            Layout.fillWidth: true; spacing: Theme.gap
            UiCombo {
                visible: panel.reviewing
                model: ["Mesh", "Compare", "Membrane"]
                Layout.fillWidth: true; hint: "Viewport display"
                currentIndex: model.indexOf(panel.s.mode)
                onActivated: App.meshFit.option("view", currentText)
            }
            Note {
                text: ({Move:"Drag on the checkpoint to place the mesh. It follows the surface.",
                        Turn:"Drag sideways to change the heading.",
                        Adjust:"Drag a dot to adjust the fit. Each dot keeps its original clearance.",
                        Keep:"Click inside an area to keep it.", Remove:"Click an area to exclude it.",
                        Project:"Face the part you want to match. Click to use its silhouette in this view.",
                        Tip:"Click a tip to preserve its corner."})[panel.s.tool] || ""
            }
            RowLayout {
                visible: ["Keep", "Remove", "Project"].includes(panel.s.tool)
                Note { text: "Radius · " + Math.round(radius.value) + " mm" }
                Slider {
                    id: radius; Layout.fillWidth: true; Layout.preferredWidth: 116
                    from: 2; to: 80; stepSize: 1; value: panel.s.radius || 12
                    Accessible.name: "Correction radius in millimetres"
                    onMoved: App.meshFit.option("radius", String(Math.round(value)))
                }
            }
            UiSection {
                title: "Placement"; inlineContent: !panel.s.docked; expanded: !panel.s.docked
                Note { text: panel.s.docked ? "Moving the whole mesh resets docking and corrections." : "" }
                RowLayout {
                    Repeater {
                        model: ["Select", "Move", "Turn"]
                        Action {
                            required property string modelData
                            text: modelData; checked: panel.s.tool === modelData
                            onClicked: App.meshFit.option("tool", modelData)
                        }
                    }
                }
                RowLayout {
                    Note { text: "Scale" }
                    UiField {
                        id: scaleField; Layout.preferredWidth: 70
                        text: ((panel.s.scale || 1) * 100).toFixed(1)
                        validator: DoubleValidator { bottom: .001; locale: "C" }
                        onEditingFinished: {
                            const scale = Number(text) / 100
                            if (Math.abs(scale - panel.s.scale) > .0005) panel.edit("transform", {scale:scale})
                        }
                    }
                    Label { text: "%"; color: Theme.muted }
                }
                Action { text: "Flip side"; onClicked: panel.edit("transform", {flip:true}) }
            }
            Action {
                objectName: "meshFitDock"; visible: !panel.s.docked
                text: "Dock to checkpoint"; primary: true; onClicked: panel.edit("dock")
            }
            UiSection {
                title: "Corrections"; visible: !!panel.s.docked; expanded: false
                UiCombo {
                    Layout.fillWidth: true; hint: "Correction tool"
                    model: ["Select", "Adjust", "Keep", "Remove", "Tip", "Project"]
                    currentIndex: model.indexOf(panel.s.tool)
                    onActivated: App.meshFit.option("tool", currentText)
                }
                Action { text: "Clear marks"; visible: !!panel.s.corrections; onClicked: panel.edit("clear") }
                UiSection {
                    title: "Branches"; expanded: false
                    Note { text: "Turn off a branch to reduce its influence on the outline." }
                    Repeater {
                        model: panel.s.branches || 0
                        UiCheck {
                            required property int index
                            text: "Branch " + (index + 1)
                            checked: !(panel.s.disabled || []).includes(index)
                            onClicked: panel.edit("branch", {index:index})
                        }
                    }
                }
            }
            RowLayout {
                visible: !!panel.s.docked
                Note { text: "Smoothing" }
                UiCombo {
                    Layout.fillWidth: true; Layout.preferredWidth: 96
                    model: ["Light", "Balanced", "Strong"]
                    currentIndex: model.indexOf(panel.s.level)
                    onActivated: panel.edit("level", {value:currentText})
                }
            }
            Action {
                objectName: "meshFitOutline"
                visible: !!panel.s.docked && !panel.reviewing
                enabled: !panel.s.source_pending && !panel.s.busy && !App.runtime.state.waiting
                text: "Find outline"; primary: true
                onClicked: App.meshFit.run("mesh_footprint.preview", {})
            }
            Repeater {
                model: panel.regions
                ColumnLayout {
                    required property var modelData
                    required property int index
                    Layout.fillWidth: true; spacing: Theme.compactGap
                    UiCheck {
                        text: "Region " + (index + 1) + " · " + modelData.area.toFixed(1) + " cm²"
                        enabled: !modelData.error; checked: (panel.s.selected || []).includes(index)
                        onClicked: panel.edit("regions", {indices:panel.toggle(panel.s.selected, index)})
                    }
                    Note { text: modelData.points + " points · " + modelData.loops + (modelData.loops === 1 ? " loop" : " loops") }
                    Note { text: modelData.error || modelData.warnings.join(" "); color: Theme.accent }
                }
            }
            UiCheck {
                visible: panel.reviewing; text: "Use mirror rules"; checked: !!panel.s.mirror
                onClicked: panel.edit("mirror", {value:checked})
            }
            Note {
                text: panel.reviewing && panel.s.mirror ? (!panel.s.selected?.length
                      ? "Select a region to preview mirroring." : panel.s.planes
                      ? panel.s.instances + " mirrored copies per region at " + panel.s.planes +
                        (panel.s.planes === 1 ? " position." : " positions.")
                      : "No mirror rule available.") : ""
            }
            Action {
                objectName: "meshFitApprove"
                visible: panel.reviewing; primary: true
                text: (panel.s.selected || []).length > 1 ? "Create Membranes" : "Create Membrane"
                enabled: !!panel.s.selected?.length && (!panel.s.mirror || !!panel.s.planes)
                         && !panel.s.busy && !panel.s.source_pending && !App.runtime.state.waiting
                onClicked: App.meshFit.run("mesh_footprint.approve", {})
            }
            Note { text: panel.reviewing ? "Creating replaces the imported mesh. Undo restores your fit." : "" }
        }
        UiCheck {
            text: "Show mesh"; checked: !!panel.s.visible
            onClicked: panel.edit("visible", {value:checked})
        }
    }
}
