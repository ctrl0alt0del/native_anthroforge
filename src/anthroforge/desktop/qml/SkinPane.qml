import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiScrollView {
    id: pane
    readonly property var state: App.skinPanel.state
    readonly property var readiness: App.skinPanel.readiness
    contentWidth: availableWidth
    function change(section,key,value) { const values={}; values[key]=value; App.runtime.run("skin.configure",{section:section,values:values}); }
    function editTopologyBudget() {
        contentItem.contentY = Math.max(0, Math.min(topologySettings.y, contentHeight - availableHeight));
        topologySettings.focusCount();
    }
    ColumnLayout {
        width: pane.availableWidth; spacing: Theme.gap
        Label { text: "Final Skin"; color: Theme.text; font.pixelSize:16; font.bold:true }
        UiCheck {
            objectName:"skinFinalMode"; text:"Update final skin"; Layout.fillWidth:true
            checked:pane.state.update_mode === "FINAL"
            hint:"Off: update Draft after anatomy edits. On: update the final pipeline."
            onClicked:App.runtime.run("skin.update_mode",{mode:checked ? "FINAL" : "DRAFT"})
        }
        Label {
            objectName:"skinConfigurationState"; Layout.fillWidth:true
            text:pane.state.configuration_state || ""; color:Theme.muted
            elide:Text.ElideRight; maximumLineCount:1
        }
        Label {
            objectName:"skinPipelineState"; Layout.fillWidth:true
            text:pane.state.pipeline?.label || ""; color:Theme.muted
            elide:Text.ElideRight; maximumLineCount:1
            ToolTip.visible:statusHover.hovered && !!pane.state.pipeline?.reason
            ToolTip.text:pane.state.pipeline?.reason || ""
            HoverHandler { id:statusHover }
        }
        UiButton {
            objectName:"skinRetry"; text:"Retry skin update"; Layout.fillWidth:true
            enabled:!!pane.state.pipeline?.can_retry
            onClicked:App.runtime.run("skin.retry",{})
        }
        UiButton { objectName:"skinBuild"; text:"Build Skin"; Layout.fillWidth:true; enabled:pane.readiness.build.available; hint:pane.readiness.build.reason; onClicked:App.runtime.run("skin.build",{}) }
        UiCombo {
            objectName:"skinDisplay"; Layout.fillWidth:true; textRole:"label"; valueRole:"id"
            model:[{id:"AUTO",label:"Follow Draft / Final mode"},{id:"TOPOLOGY",label:"Show topology"},{id:"FINAL",label:"Show final skin"},{id:"NONE",label:"Hide skin"}]
            currentIndex:indexOfValue(pane.state.display || "AUTO")
            onActivated:App.runtime.run("workspace.update",{skin_display:currentValue})
        }
        SkinTopologySettings { id:topologySettings; settings:pane.state.topology_settings; onEdited:(key,value)=>pane.change("topology_settings",key,value) }
        SkinTopologyContributorSettings {
            contributor:pane.state.contributor || ({})
            onEditDocumentBudget:pane.editTopologyBudget()
        }
        UiButton { objectName:"skinBuildTopology"; text:"Rebuild topology"; Layout.fillWidth:true; enabled:pane.readiness.topology.available; hint:pane.readiness.topology.reason; onClicked:App.runtime.run("skin.topology.build",{}) }
        SkinDeformationSettings { settings:pane.state.deformation_settings; onEdited:(key,value)=>pane.change("deformation_settings",key,value) }
        UiButton {
            objectName:"skinBuildReference"; text:"Rebuild deformation reference"; Layout.fillWidth:true
            enabled:pane.readiness.reference.available
            hint:pane.readiness.reference.reason || "Initialize skin deformation from the current anatomy and topology."
            onClicked:App.runtime.run("skin.reference.build",{})
        }
        UiButton {
            objectName:"skinUpdate"; text:"Update skin"; Layout.fillWidth:true
            enabled:pane.readiness.update.available; hint:pane.readiness.update.reason
            onClicked:App.runtime.run("skin.evaluate",{})
        }
        SkinFits { adapter: App.skinPanel.fits }
        SkinReports { reports:pane.state.reports || ({}) }
        SkinExport { }
    }
}
