import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiDialog {
    id: dialog
    objectName: "preferencesDialog"
    title: "Preferences"
    modal: true; anchors.centerIn: parent
    width: Math.min(620, parent.width-48)
    height: Math.min(implicitHeight, parent.height-48)
    standardButtons: Dialog.Close
    onAboutToShow: App.preferences.refresh()
    contentItem: UiScrollView {
        id: scroller
        implicitHeight: settings.implicitHeight
        contentWidth: availableWidth; clip: true
    ColumnLayout {
        id: settings
        width: scroller.availableWidth; spacing: Theme.gap
        Label { text: "PROJECTS"; color: Theme.muted; font.pixelSize: 11 }
        UiCheck { objectName:"autosaveEnabled"; text:"Autosave recovery copies"; checked:App.preferences.state.autosave_enabled; onClicked:App.preferences.setAutosaveEnabled(checked) }
        NumericSetting { objectName:"autosaveMinutes"; label:"Interval · minutes"; decimals:0; minimum:1; maximum:1440; live:false; enabled:App.preferences.state.autosave_enabled; value:App.preferences.state.autosave_minutes; onEdited:value=>App.preferences.setAutosaveMinutes(value) }
        Label { text:"Keep the latest three copies per project. Active calculations use the latest committed revision."; color:Theme.muted; Layout.fillWidth:true; wrapMode:Text.Wrap }
        RowLayout {
            Layout.fillWidth:true
            UiButton { objectName:"preferencesRecover"; text:"Recover autosave…"; onClicked:{ dialog.close(); App.projectLibrary.showRecovery(); } }
            UiButton { objectName:"preferencesAutosaveFolder"; text:"Open autosave folder"; hint:"Browse the recovery copies saved on this computer."; onClicked:App.projectLibrary.recoveryBrowser.showFolder() }
        }
        UiButton {
            objectName:"preferencesFileAssociation"; text:"Set file association…"
            enabled:!App.systemIntegration.associationUnavailable
            hint:App.systemIntegration.associationUnavailable || "Open .anthroforge projects from File Explorer.\nChoose AnthroForge in Windows Default Apps."
            onClicked:App.systemIntegration.setupAssociation()
        }
        Label { text: "COMPUTATION"; color: Theme.muted; font.pixelSize: 11 }
        RowLayout {
            Layout.fillWidth: true
            Label { text: "Skeletal guide updates"; color: Theme.text; Layout.fillWidth: true }
            UiCombo {
                objectName: "guideUpdateMethod"; Layout.preferredWidth: 240
                model: ["Kinetic Facade", "Harmonic tracing (experimental)"]
                currentIndex: App.preferences.state.guide_update === "HARMONIC" ? 1 : 0
                onActivated: App.preferences.setGuideUpdate(currentIndex === 1 ? "HARMONIC" : "KINETIC")
                hint: "Applies to the next skeletal guide update. The first harmonic update captures bone influences."
            }
        }
        NumericSetting {
            objectName: "scpMinimumThickness"
            label: "Minimum SCP enclosure thickness"
            hint: "Thickness used for thin skeletal shapes on the next guide build."
            length: true; live: false; decimals: 6
            value: App.preferences.state.scp_minimum_thickness
            onEdited: value => App.preferences.setScpMinimumThickness(value)
        }
        RowLayout {
            Layout.fillWidth: true; spacing: Theme.gap
            Label { text: "ROUTED solver"; color: Theme.text; Layout.fillWidth: true }
            UiHelp {
                explanation: "Choose the solver that routes curves around obstacles.\nCustom is the default. PIQP can be faster for dense routes with many contacts; neither is faster for every curve."
            }
            UiCombo {
                objectName: "routingBackend"; Layout.preferredWidth: 200
                model: ["Custom", "PIQP"]
                currentIndex: App.preferences.state.routing_backend === "PIQP" ? 1 : 0
                onActivated: App.preferences.setBackend(currentIndex === 1 ? "PIQP" : "CUSTOM")
                hint: "Numerical solver used to route curves and fibers around obstacles"
            }
        }
        Label {
            Layout.fillWidth: true; wrapMode: Text.WordWrap; color: Theme.muted
            text: "Used on the next calculation. Use Recalculate to update current results."
        }
        RowLayout {
            Layout.fillWidth: true; spacing: Theme.gap
            Label { text: "Fiber propagation"; color: Theme.text; Layout.fillWidth: true }
            UiHelp {
                explanation: "Choose how fibers change shape when their supports move.\nSmooth Shape Preservation spreads motion while retaining the curve's shape and attachment points. Local Surface Following deforms the curve separately near each support. Neither guarantees obstacle clearance; Routed is a separate path engine."
            }
            UiCombo {
                objectName: "fiberPropagation"; Layout.preferredWidth: 260
                model: ["Smooth Shape Preservation", "Local Surface Following"]
                currentIndex: App.preferences.state.fiber_propagation === "LOCAL_SURFACE" ? 1 : 0
                onActivated: App.preferences.setFiberPropagation(currentIndex === 1 ? "LOCAL_SURFACE" : "SMOOTH_SHAPE")
                hint: "Applies to future calculations; current results stay unchanged"
            }
        }
        RowLayout {
            Layout.fillWidth: true; spacing: Theme.gap
            Label { text: "Skin tissue surface"; color: Theme.text; Layout.fillWidth: true }
            UiHelp {
                explanation: "Choose which tissue surface drives skin deformation.\nFinished uses the cropped surface after relaxation. Uncropped inflation uses the inflated rest shape before those stages. Both sides contribute.\nUsed when building a new skin reference; existing references retain their source choice."
            }
            UiCombo {
                objectName: "skinTissueSurface"; Layout.preferredWidth: 260
                model: ["Finished (cropped)", "Uncropped inflation"]
                currentIndex: App.preferences.state.skin_tissue_surface === "INFLATED_REST" ? 1 : 0
                onActivated: App.preferences.setSkinTissueSurface(currentIndex === 1 ? "INFLATED_REST" : "FINISHED")
                hint: "Tissue surface used by new skin deformation references"
            }
        }
        Label { text: "CURVE CONVERSION"; color: Theme.muted; font.pixelSize: 11 }
        RowLayout {
            Layout.fillWidth: true; spacing: Theme.gap
            Label { text: "Switch to ROUTED"; color: Theme.text; Layout.fillWidth: true }
            UiHelp {
                explanation: "Endpoints only lets the solver find the path between endpoints. Shared junctions and anatomical binding points are also kept. Closed curves keep all points. Applies only to future engine switches."
            }
            UiCombo {
                objectName: "routingConversionPoints"; Layout.preferredWidth: 200
                model: ["Endpoints only", "All curve points"]
                currentIndex: App.preferences.state.routing_conversion_points === "ALL_POINTS" ? 1 : 0
                onActivated: App.preferences.setRoutingConversionPoints(currentIndex === 1 ? "ALL_POINTS" : "ENDPOINTS")
                hint: "Control points retained when switching to the ROUTED engine"
            }
        }
        Label { text: "Preferences apply to all projects on this computer."; color: Theme.muted; font.pixelSize: 11; Layout.fillWidth:true; wrapMode:Text.Wrap }
        Label {
            objectName: "preferencesError"; Layout.fillWidth: true; Layout.preferredHeight: 50
            wrapMode: Text.WordWrap; color: Theme.danger; text: App.preferences.state.error
        }
    }
    }
}
