import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiDialog {
    id: dialog
    objectName: "preferencesDialog"
    title: "Preferences"
    modal: true; anchors.centerIn: parent
    width: Math.min(720, parent.width - 24)
    height: Math.min(460, parent.height - 24)
    standardButtons: Dialog.Close
    property int category: 0
    onAboutToShow: App.preferences.refresh()
    contentItem: RowLayout {
        spacing: Theme.sectionGap
        ColumnLayout {
            Layout.preferredWidth: dialog.width < 520 ? 110 : 152
            Layout.alignment: Qt.AlignTop
            spacing: Theme.compactGap
            Repeater {
                model: ["Projects", "Skeletal guide", "Curves and fibers"]
                UiButton {
                    required property int index
                    required property string modelData
                    objectName: "preferencesCategory" + index
                    text: modelData; checked: index === dialog.category
                    alignLeft: true; Layout.fillWidth: true
                    onClicked: dialog.category = index
                }
            }
        }
        Rectangle { color: Theme.border; implicitWidth: 1; Layout.fillHeight: true }
        UiScrollView {
            id: scroller
            Layout.fillWidth: true; Layout.fillHeight: true
            contentWidth: availableWidth; clip: true
            ColumnLayout {
                width: scroller.availableWidth; spacing: Theme.sectionGap
                ColumnLayout {
                    visible: dialog.category === 0; Layout.fillWidth: true; spacing: Theme.gap
                    UiCheck { objectName:"autosaveEnabled"; text:"Autosave recovery copies"; checked:App.preferences.state.autosave_enabled; onClicked:App.preferences.setAutosaveEnabled(checked) }
                    NumericSetting { objectName:"autosaveMinutes"; label:"Interval · minutes"; decimals:0; minimum:1; maximum:1440; live:false; enabled:App.preferences.state.autosave_enabled; value:App.preferences.state.autosave_minutes; onEdited:value=>App.preferences.setAutosaveMinutes(value) }
                    NumericSetting {
                        objectName: "autosaveMaxFiles"
                        label: "Maximum autosaves"
                        decimals: 0; minimum: 1; maximum: 2147483647; step: 1; live: false
                        value: App.preferences.state.autosave_max_files
                        onEdited: value => App.preferences.setAutosaveMaxFiles(value)
                    }
                    Label { text:"Keeps one recovery copy per project and removes the oldest when the limit is exceeded. Active calculations use the latest committed revision."; color:Theme.muted; Layout.fillWidth:true; wrapMode:Text.Wrap }
                    Flow {
                        Layout.fillWidth:true; spacing: Theme.gap
                        UiButton { objectName:"preferencesRecover"; text:"Recover autosave…"; onClicked:{ dialog.close(); App.projectLibrary.showRecovery(); } }
                        UiButton { objectName:"preferencesAutosaveFolder"; text:"Open autosave folder"; hint:"Browse the recovery copies saved on this computer."; onClicked:App.projectLibrary.recoveryBrowser.showFolder() }
                    }
                    UiButton {
                        objectName:"preferencesFileAssociation"; text:"Set file association…"
                        enabled:!App.systemIntegration.associationUnavailable
                        hint:App.systemIntegration.associationUnavailable || "Open .anthroforge projects from File Explorer.\nChoose AnthroForge in Windows Default Apps."
                        onClicked:App.systemIntegration.setupAssociation()
                    }
                }
                ColumnLayout {
                    visible: dialog.category === 1; Layout.fillWidth: true; spacing: Theme.gap
                    PreferenceChoice {
                        controlName: "guideUpdateMethod"; label: "Skeletal guide updates"
                        choices: ["Kinetic Facade", "Harmonic tracing (experimental)"]; selected: App.preferences.state.guide_update === "HARMONIC" ? 1 : 0
                        onChosen: index => App.preferences.setGuideUpdate(index === 1 ? "HARMONIC" : "KINETIC")
                        hint: "Applies to the next skeletal guide update."
                    }
                    NumericSetting {
                        objectName: "scpMinimumThickness"
                        label: "Minimum SCP enclosure thickness"
                        hint: "Thickness used for thin skeletal shapes on the next guide build."
                        length: true; live: false; decimals: 6
                        value: App.preferences.state.scp_minimum_thickness
                        onEdited: value => App.preferences.setScpMinimumThickness(value)
                    }
                    PreferenceChoice {
                        controlName: "guideCacheMode"; label: "CUDA contact cache"
                        choices: ["Automatic", "Custom capacity"]; selected: App.preferences.state.contact_cache_slots > 0 ? 1 : 0
                        onChosen: index => App.preferences.setContactCacheSlots(index === 1 ? 1048576 : 0)
                        hint: "Automatic sizes the contact cache to the available workspace for each guide build."
                    }
                    NumericSetting {
                        objectName: "contactCacheSlots"; label: "Cache capacity (records)"
                        visible: App.preferences.state.contact_cache_slots > 0
                        minimum: 1024; maximum: 4194304; decimals: 0; step: 1; live: false
                        value: App.preferences.state.contact_cache_slots || 1048576
                        onEdited: value => App.preferences.setContactCacheSlots(value)
                    }
                }
                ColumnLayout {
                    visible: dialog.category === 2; Layout.fillWidth: true; spacing: Theme.gap
                    PreferenceChoice {
                        controlName: "routingBackend"; label: "ROUTED solver"
                        choices: ["Custom", "PIQP"]; selected: App.preferences.state.routing_backend === "PIQP" ? 1 : 0
                        onChosen: index => App.preferences.setBackend(index === 1 ? "PIQP" : "CUSTOM")
                        hint: "Solver used when curves and fibers route around obstacles."
                    }
                    PreferenceChoice {
                        controlName: "routingConversionPoints"; label: "Points retained when switching to ROUTED"
                        choices: ["Endpoints only", "All curve points"]; selected: App.preferences.state.routing_conversion_points === "ALL_POINTS" ? 1 : 0
                        onChosen: index => App.preferences.setRoutingConversionPoints(index === 1 ? "ALL_POINTS" : "ENDPOINTS")
                        hint: "Shared junctions and anatomical bindings are kept. Closed curves keep all points."
                    }
                    PreferenceChoice {
                        controlName: "fiberPropagation"; label: "Fiber propagation"
                        choices: ["Smooth Shape Preservation", "Local Surface Following"]; selected: App.preferences.state.fiber_propagation === "LOCAL_SURFACE" ? 1 : 0
                        onChosen: index => App.preferences.setFiberPropagation(index === 1 ? "LOCAL_SURFACE" : "SMOOTH_SHAPE")
                        hint: "How fibers follow their supports during the next calculation."
                    }
                }
                Label {
                    objectName: "preferencesError"; Layout.fillWidth: true; visible: !!text
                    wrapMode: Text.Wrap; color: Theme.danger; text: App.preferences.state.error
                }
            }
        }
    }
}
