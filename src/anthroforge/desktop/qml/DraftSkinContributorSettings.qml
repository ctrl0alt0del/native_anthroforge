import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiSection {
    id: section
    required property var source
    property bool guidePanel: false
    property var densityParameter: null
    readonly property var settings: source.settings || ({})
    readonly property var draft: source.draft || ({})
    readonly property var limb: settings.limb
    readonly property var choices: draft.choices || []
    readonly property var modes: choices.map(choice => choice.value)
    title: (densityParameter ? "Selected SCP · " : "Draft skin · ") + (source.name || "")
    stateKey: guidePanel ? "guide/selectedScp" : "scp/draftSkin"
    expanded: guidePanel
    visible: draft.configurable === true && App.skinPanel.state.draft_settings?.backend === "AVBD"
    enabled: source.editable === true
    function change(key, value) {
        const values = {}; values[key] = value;
        App.runtime.run("skin.contributor.configure", {owner:source.owner, values:values})
    }
    function radius(key, value) {
        const patch = {}; patch[key] = value; change("limb", patch)
    }
    ColumnLayout {
        visible: !!section.densityParameter
        Layout.fillWidth: true
        UiCheck {
            objectName: "scpOverridePatchDensity"
            enabled: section.draft.child === true && !!section.source.surface && section.draft.mode !== "FILL"
            text: "Override project density"
            checked: section.settings.patch_remesh_density != null
            onClicked: section.change("patch_remesh_density", checked ? section.densityParameter.value : null)
        }
        NumericSetting {
            objectName: "scpPatchRemeshDensity"
            label: section.densityParameter?.label || ""
            enabled: section.draft.child === true && !!section.source.surface && section.draft.mode !== "FILL" && section.settings.patch_remesh_density != null
            value: section.source.effective?.patch_remesh_density ?? 1
            minimum: section.densityParameter?.minimum ?? 0
            decimals: section.densityParameter?.decimals ?? 2
            step: section.densityParameter?.step ?? 0.25
            hint: "Applies to this SCP and its mirrored patches. The first enclosure uses Initial root vertices."
            live: false
            onEdited: value => section.change("patch_remesh_density", value)
        }
        Label {
            visible: !!section.source.reason
            text: section.source.reason || ""; color: Theme.muted
            Layout.fillWidth: true; wrapMode: Text.Wrap
        }
        Label {
            visible: !section.draft.child || section.draft.mode === "FILL" || !section.source.surface
            text: !section.source.surface ? "A mesh is required to generate a patch."
                  : section.draft.mode === "FILL" ? "Fill Region uses its own surface construction."
                  : "Initial root vertices controls the first enclosure."
            color: Theme.muted; Layout.fillWidth: true; wrapMode: Text.Wrap
        }
    }
    UiCombo {
        objectName: "scpSkinMode"; Layout.fillWidth: true
        model: section.choices.map(choice => choice.label)
        currentIndex: section.modes.indexOf(section.settings.build_mode || "INHERIT")
        onActivated: section.change("build_mode", section.modes[currentIndex])
    }
    Label {
        visible: section.settings.build_mode === "INHERIT"
        text: (section.draft.mode_label || "") +
              (section.draft.mode_source ? " from " + section.draft.mode_source :
               " (" + section.draft.default_label + ")")
        color: Theme.muted; Layout.fillWidth: true; wrapMode: Text.Wrap
    }
    Label {
        visible: section.draft.mode === "FILL"
        text: "Fill Region is saved. Building this region still requires compartment inputs."
        color: Theme.muted; wrapMode: Text.Wrap; Layout.fillWidth: true
    }
    UiButton {
        visible: section.draft.child === true
        objectName: "scpSkinLimb"; text: section.limb ? "Remove limb" : "Start limb here"
        onClicked: section.change("limb", section.limb ? null : ({}))
    }
    Label {
        visible: !section.limb && !!section.draft.limb_source
        text: "Limb from " + (section.draft.limb_source || ""); color: Theme.muted
    }
    Repeater {
        model: section.limb ? [{key:"rest_radius",label:"Material radius",autoValue:section.draft.auto_rest},
                               {key:"boundary_radius",label:"Boundary radius",autoValue:section.draft.auto_boundary}] : []
        ColumnLayout {
            required property var modelData
            readonly property bool automatic: section.limb?.[modelData.key] == null
            Layout.fillWidth: true
            UiCombo {
                model: [modelData.label + " · Auto", modelData.label + " · Manual"]
                currentIndex: automatic ? 0 : 1; Layout.fillWidth: true
                onActivated: if (!currentIndex) section.radius(modelData.key, null)
                             else if (modelData.autoValue > 0) section.radius(modelData.key, modelData.autoValue)
                             else manualInput.focusValue()
            }
            NumericSetting {
                id: manualInput; live: false; length: true; minimum: 0; decimals: 5
                label: automatic && !modelData.autoValue ? "Enter manual radius" : modelData.label
                value: section.limb?.[modelData.key] ?? modelData.autoValue ?? 0
                onEdited: value => { if (value > 0) section.radius(modelData.key, value) }
            }
        }
    }
    Label {
        visible: !!section.limb && (section.limb.rest_radius == null || section.limb.boundary_radius == null) && !!section.draft.radius_reason
        text: section.draft.radius_reason || ""; wrapMode: Text.Wrap; Layout.fillWidth: true; color: Theme.muted
    }

}
