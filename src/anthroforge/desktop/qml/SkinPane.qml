import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiScrollView {
    id: pane
    signal reportRequested(string report)
    readonly property var state: App.skinPanel.state
    readonly property var readiness: App.skinPanel.readiness
    contentWidth: availableWidth
    function change(section,key,value) { const values={}; values[key]=value; App.runtime.run("skin.configure",{section:section,values:values}); }
    function editTopologyBudget() {
        modes.choice = "Topology"
        Qt.callLater(focusBudget)
    }
    function focusBudget() {
        contentItem.contentY = Math.max(0, Math.min(topologySettings.mapToItem(contentItem.contentItem,0,0).y, contentHeight - availableHeight));
        topologySettings.focusCount();
    }
    ColumnLayout {
        width: pane.availableWidth; spacing: Theme.gap * 2
        Pane {
            Layout.fillWidth: true; padding: Theme.inset
            background: Rectangle { radius: Theme.radius + 3; color: Theme.header }
            contentItem: ColumnLayout {
                spacing: 4
                Label {
                    objectName:"skinPipelineState"; Layout.fillWidth:true
                    text:pane.state.pipeline?.label || ""; color:pane.state.pipeline?.can_retry ? Theme.accent : Theme.text; font.pixelSize: 15; font.weight: Font.DemiBold
                    wrapMode:Text.Wrap
                    ToolTip.visible:statusHover.hovered && !!pane.state.pipeline?.reason
                    ToolTip.text:pane.state.pipeline?.reason || ""
                    HoverHandler { id:statusHover }
                }
                Label {
                    objectName:"skinConfigurationState"; Layout.fillWidth:true
                    text:pane.state.configuration_state || ""; color:Theme.muted
                    elide:Text.ElideRight; maximumLineCount:1
                }
                UiButton {
                    objectName:"skinRetry"; text:"Retry skin update"; Layout.fillWidth:true
                    visible:!!pane.state.pipeline?.can_retry; enabled:visible
                    onClicked:App.runtime.run("skin.retry",{})
                }
            }
        }
        StageEditor {
            id: modes; title: "Final skin"; modesName: "skinMode"
            choices: [{name:"Build",icon:"shell"},{name:"Topology",icon:"mesh"}]
                .concat(pane.state.contributor?.scp || pane.state.contributor?.flow_available ? [{name:"Contributor",icon:"target"}] : [],
                        [{name:"Deformation",icon:"projection"},{name:"Saved fits",icon:"folder"}])
            UiButton { visible: modes.current === "Build"; objectName:"skinBuild"; primary:true; text:"Build Skin"; Layout.fillWidth:true; enabled:pane.readiness.build.available; hint:pane.readiness.build.reason; onClicked:App.runtime.run("skin.build",{}) }
            Label { visible: modes.current === "Build"; text: "After anatomy edits, update"; color: Theme.muted }
            UiCombo {
                visible: modes.current === "Build"; objectName: "skinFinalMode"; Layout.fillWidth: true
                model: ["Draft skin","Final skin"]; currentIndex: pane.state.update_mode === "FINAL" ? 1 : 0
                onActivated: index => App.runtime.run("skin.update_mode",{mode:index ? "FINAL" : "DRAFT"})
            }
            SkinTopologySettings { visible: modes.current === "Topology"; id:topologySettings; settings:pane.state.topology_settings; onEdited:(key,value)=>pane.change("topology_settings",key,value) }
            ColumnLayout { Layout.fillWidth: true; visible: modes.current === "Contributor"
                SkinTopologyContributorSettings {
                    contributor:pane.state.contributor || ({})
                    onEditDocumentBudget:pane.editTopologyBudget()
                }
            }
            UiButton { visible: modes.current === "Topology"; objectName:"skinBuildTopology"; text:"Rebuild topology"; Layout.fillWidth:true; enabled:pane.readiness.topology.available; hint:pane.readiness.topology.reason; onClicked:App.runtime.run("skin.topology.build",{}) }
            SkinDeformationSettings { visible: modes.current === "Deformation"; settings:pane.state.deformation_settings; onEdited:(key,value)=>pane.change("deformation_settings",key,value) }
            UiButton {
                visible: modes.current === "Deformation"; objectName:"skinBuildReference"; text:"Rebuild deformation reference"; Layout.fillWidth:true
                enabled:pane.readiness.reference.available
                hint:pane.readiness.reference.reason || "Initialize skin deformation from the current anatomy and topology."
                onClicked:App.runtime.run("skin.reference.build",{})
            }
            UiButton {
                visible: modes.current === "Deformation"; objectName:"skinUpdate"; text:"Update skin"; Layout.fillWidth:true
                enabled:pane.readiness.update.available; hint:pane.readiness.update.reason
                onClicked:App.runtime.run("skin.evaluate",{})
            }
            ColumnLayout { Layout.fillWidth: true; visible: modes.current === "Saved fits"
                SkinFits { adapter: App.skinPanel.fits; onInspectRequested: pane.reportRequested("Fit") }
            }
            UiButton { visible: modes.current === "Build"; text: "Inspect skin report"; Layout.fillWidth: true; onClicked: pane.reportRequested("Skin") }
            SkinExport { visible: modes.current === "Build" }
        }
    }
}
