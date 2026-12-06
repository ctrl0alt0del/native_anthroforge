import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiScrollView {
    id: pane
    property string section: "Relationships"
    readonly property bool geometry: section === "Geometry"
    readonly property bool tissue: section === "Tissue stages"
    contentWidth:availableWidth; clip:true
    function showBlockers() {
        section = "Relationships"
        dependencies.expanded = true
        Qt.callLater(() => {
            const top = dependencies.blockers.mapToItem(contentItem.contentItem,0,0).y
            contentItem.contentY = Math.max(0, Math.min(top,contentHeight-availableHeight))
        })
    }
    onSectionChanged: if (contentItem) contentItem.contentY = 0
    ColumnLayout {
        width:pane.availableWidth; spacing:Theme.gap
        UiCombo {
            Layout.fillWidth: true; Accessible.name: "Evidence to inspect"
            model: App.selection.selectedData.is_tissue ? ["Relationships","Geometry","Placement","Tissue stages"] : ["Relationships","Geometry","Placement"]
            currentIndex: Math.max(0,model.indexOf(pane.section))
            onActivated: pane.section = currentText
            onModelChanged: if (!model.includes(pane.section)) pane.section = "Relationships"
        }
        UiButton { visible: pane.section === "Relationships"; text:"Inspect neighborhood"; Layout.fillWidth:true; enabled:!!App.selection.selectedId && !App.runtime.state.waiting; hint:"Show this object, its sources, supports and attachments. Restore returns to the previous view."; onClicked:App.neighborhoodView.inspect() }
        UiButton { text:"Restore previous view"; Layout.fillWidth:true; visible:App.neighborhoodView.state.active; onClicked:App.neighborhoodView.restore() }
        UiButton { text:"Check geometry"; Layout.fillWidth:true; visible:pane.geometry && !!App.selection.selectedId && !App.selection.selectedData.is_tissue; enabled:App.spatialEvidence.state.available; hint:enabled ? "Check the accepted surface for crossings and degenerate faces. Results are advisory." : App.spatialEvidence.state.reason; onClicked:App.spatialEvidence.check(App.selection.selectedId,"final") }
        UiButton { text:"Hide finding"; Layout.fillWidth:true; visible:App.spatialEvidence.state.active; onClicked:App.spatialEvidence.clear() }
        SurfaceMeasurements { visible:pane.geometry && App.spatialEvidence.state.available }
        TissueSections { visible:pane.geometry && App.spatialEvidence.state.available && !App.selection.selectedData.is_tissue }
        PlacementInspection { visible: pane.section === "Placement" }
        TissueInspection { visible:pane.tissue && !!App.selection.selectedData.is_tissue; expanded:true; stateKey:"inspect/tissue" }
        DependencyInspector { id: dependencies; visible:pane.section === "Relationships" && !!App.selection.selectedId; expanded:true; stateKey:"inspect/dependencies" }
        Label { visible:!App.selection.selectedId; text:"Select an object to inspect its result and relationships."; color:Theme.muted; Layout.fillWidth:true; wrapMode:Text.Wrap }
    }
}
