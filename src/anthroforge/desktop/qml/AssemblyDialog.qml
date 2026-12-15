import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiDialog {
    id: dialog
    objectName: "assemblyDialog"
    property var service: App.assemblyPanel
    title: service.state.repair ? "Resolve imported references" : "Import Anatomy from Project"
    modal: true; anchors.centerIn: parent
    width: Math.min(1100,parent.width-40); height: Math.min(840,parent.height-40)
    closePolicy: Popup.CloseOnEscape
    onClosed: service.cancel()
    Connections { target: dialog.service; function onRequested() { dialog.open(); } function onFinished() { dialog.close(); } }
    contentItem: ColumnLayout {
        spacing: Theme.gap
        UiSearchChoice {
            Layout.fillWidth: true; visible: !dialog.service.state.repair && choices.length > 0
            choices: dialog.service.state.variants || []
            text: "Include variants / checkpoints · " + (dialog.service.state.options?.variants || []).length
            placeholder: "Search alternatives to include"
            onChosen: row => dialog.service.toggleVariant(row)
        }
        UiCombo {
            objectName: "assemblyGuideLayers"
            visible: !dialog.service.state.repair
            Layout.fillWidth: true
            model: ["Choose how to import guided tissue", "Include lower supporting anatomy", "Map to a destination layer"]
            currentIndex: ["", "include_supports", "map"].indexOf(dialog.service.state.options?.guide_strategy || "")
            onActivated: index => dialog.service.option("guide_strategy", ["", "include_supports", "map"][index])
        }
        Repeater {
            model: dialog.service.state.options?.guide_strategy === "map" ? dialog.service.state.guide_layers || [] : []
            UiCombo {
                required property var modelData
                Layout.fillWidth: true
                readonly property var targets: App.skinPanel.state.guides?.checkpoints?.filter(r => r.assignable) || []
                readonly property var mapping: dialog.service.state.options?.guide_layer_map || ({})
                model: ["Source checkpoint " + modelData.number + " · choose destination"].concat(
                    targets.map(row => "Source " + modelData.number + " → destination " + row.number))
                currentIndex: targets.findIndex(row => row.id === mapping[modelData.id]) + 1
                onActivated: index => dialog.service.option("guide_layer_map",
                    Object.assign({}, mapping, {[modelData.id]: index ? targets[index-1].id : ""}))
            }
        }
        UiCombo {
            objectName: "assemblyGuideSettings"
            visible: !dialog.service.state.repair
            Layout.fillWidth: true
            model: ["Choose how to import guide settings", "Keep destination guide settings", "Apply source guide settings"]
            currentIndex: ["", "keep_destination", "apply_source"].indexOf(dialog.service.state.options?.guide_settings || "")
            onActivated: index => dialog.service.option("guide_settings", ["", "keep_destination", "apply_source"][index])
        }
        RowLayout {
            visible: !dialog.service.state.repair
            UiCheck { text: "Include attached tissues"; checked: !!dialog.service.state.options?.include_attached_tissues; onClicked: dialog.service.option("include_attached_tissues",checked) }
            Label { text: "Destination parent"; color: Theme.muted }
            UiSearchChoice {
                objectName: "assemblyParent"; Layout.fillWidth: true
                choices: dialog.service.state.parents || []; placeholder: "Search destination anatomy"
                text: choices.find(r=>r.id===dialog.service.state.parent)?.name || choices[0]?.name || "No anatomy parent"
                enabled: choices.length>0
                onChosen: row=>dialog.service.option("parent",row.id)
            }
            UiCheck { text: "Rebind roots"; checked: !!dialog.service.state.options?.rebind_roots; onClicked: dialog.service.option("rebind_roots",checked); hint: "Choose new attachment locations for imported SCP roots when their original parent differs" }
        }
        SplitView {
            Layout.fillWidth: true; Layout.fillHeight: true; Layout.minimumHeight: 360
            handle: Rectangle { implicitWidth: 6; color: Theme.border }
            ColumnLayout {
                visible: !dialog.service.state.repair
                SplitView.preferredWidth: 390; SplitView.minimumWidth: 260
                UiTabBar {
                    id: tabs; Layout.fillWidth: true
                    UiTabButton { text: "Anatomy" }
                    UiTabButton { text: "Construction" }
                }
                StackLayout {
                    Layout.fillWidth: true; Layout.fillHeight: true; currentIndex: tabs.currentIndex
                    AssemblySelection { choices: dialog.service.anatomyModel }
                    AssemblySelection { choices: dialog.service.constructionModel }
                }
            }
            ColumnLayout {
                SplitView.fillWidth: true; SplitView.minimumWidth: 390
                UiTabBar {
                    id: details; Layout.fillWidth: true
                    UiTabButton { text: "Mappings" }
                    UiTabButton { text: "Footprints and attachments"; enabled: !!dialog.service.state.evidence?.length }
                }
                StackLayout {
                    Layout.fillWidth: true; Layout.fillHeight: true; currentIndex: details.currentIndex
                    AssemblyMappings { service: dialog.service }
                    AssemblyEvidence { evidence: dialog.service.state.evidence || [] }
                }
            }
        }
        Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: Theme.border }
        RowLayout {
            Layout.fillWidth: true; Layout.minimumHeight: 70; Layout.maximumHeight: 70
            ScrollView {
                Layout.fillWidth: true; Layout.fillHeight: true
                Label {
                    width: parent.width; color: Theme.muted; wrapMode: Text.Wrap
                    text: dialog.service.state.error || dialog.service.state.source_error || (dialog.service.state.findings || []).map(f=>f.message).join("\n") || (dialog.service.state.source_state==="loading" ? "Reading project…" : dialog.service.state.state==="preparing" ? "Preparing selection…" : dialog.service.state.ready ? "Ready. Source placement is preserved. " + (dialog.service.state.unresolved ? dialog.service.state.unresolved + " references will need resolving." : "") : "Select anatomy or construction to import.")
                }
            }
            UiButton { text: "Cancel"; onClicked: dialog.close() }
            UiButton { objectName: "assemblyCommit"; text: dialog.service.state.repair ? "Resolve" : "Import"; primary: true; enabled: !!dialog.service.state.ready; onClicked: dialog.service.apply() }
        }
    }
}
