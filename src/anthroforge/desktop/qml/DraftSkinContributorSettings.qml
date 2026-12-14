import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiSection {
    id: section
    required property var source
    signal editBatch(string key)
    readonly property string batchName: App.skinPanel.state.guides?.batches?.find(b => b.id === draft.batch)?.label || ""
    property bool guidePanel: false
    property var densityParameter: null
    readonly property var settings: source.settings || ({})
    readonly property var draft: source.draft || ({})
    readonly property bool batched: draft.mode === "BATCH"
    readonly property bool patch: (draft.child || batched) && !!source.surface && draft.mode !== "FILL"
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
    GuideBatchDialog { id: chooser }
    ChainDialog { id: chains }
    GuideCombo {
        objectName: "scpSkinMode"
        Accessible.name: "Guide processing · " + currentText
        model: section.choices.map(choice => choice.label)
        readonly property int authored: section.modes.indexOf(section.draft.connected ? "FILL" :
            section.batched ? "BATCH" : section.settings.build_mode || "INHERIT")
        currentIndex: authored
        onActivated: {
            const mode = section.modes[currentIndex]
            if (mode === "FILL") chains.choose(section.source.owner)
            else if (mode === "BATCH") chooser.choose(section.source.owner)
            else if (section.batched) chooser.choose(section.source.owner, mode)
            else section.change("build_mode", mode)
            currentIndex = Qt.binding(() => authored)
        }
    }
    Label {
        visible: !section.batched && section.settings.build_mode === "INHERIT"
        text: (section.draft.mode_label || "") +
              (section.draft.mode_source ? " from " + section.draft.mode_source :
               " (" + section.draft.default_label + ")")
        color: Theme.muted; Layout.fillWidth: true; wrapMode: Text.Wrap
    }
    UiButton {
        objectName: "connectChains"
        text: "Connect chains…"
        Layout.fillWidth: true
        onClicked: chains.choose(section.source.owner)
    }
    Label {
        visible: section.draft.mode === "FILL"
        text: "Choose the chains to fill before rebuilding this region."
        color: Theme.muted; wrapMode: Text.Wrap; Layout.fillWidth: true
    }
    GridLayout {
        visible: section.batched
        Layout.fillWidth: true
        columns: section.width < 195 ? 1 : 2
        columnSpacing: Theme.gap
        rowSpacing: Theme.compactGap
        Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            text: "Batch · " + section.batchName
            color: Theme.text
        }
        RowLayout {
            spacing: Theme.compactGap
            ToolIcon {
                objectName: "editContributorBatch"
                glyph: "sliders"
                text: "Edit " + section.batchName + " batch"
                implicitWidth: Theme.controlHeight
                onClicked: section.editBatch(section.draft.batch)
            }
            UiButton {
                objectName: "moveToBatch"
                text: "Move…"
                Accessible.name: "Move to batch"
                onClicked: chooser.choose(section.source.owner)
            }
        }
    }
    ColumnLayout {
        visible: !!section.densityParameter
        Layout.fillWidth: true
        UiCheck {
            objectName: "scpOverridePatchDensity"
            visible: section.patch
            Layout.fillWidth: true
            text: "Override project density"
            checked: section.settings.patch_remesh_density != null
            onClicked: section.change("patch_remesh_density", checked ? section.densityParameter.value : null)
        }
        NumericSetting {
            objectName: "scpPatchRemeshDensity"
            label: section.densityParameter?.label || ""
            visible: section.patch && section.settings.patch_remesh_density != null
            stacked: section.width < 200
            value: section.source.effective?.patch_remesh_density ?? 1
            minimum: section.densityParameter?.minimum ?? 0
            decimals: section.densityParameter?.decimals ?? 2
            step: section.densityParameter?.step ?? 0.25
            hint: section.batched ? "Highest density per connected contour, including a batched root." : "Applies to this SCP and its mirrors."
            live: false
            onEdited: value => section.change("patch_remesh_density", value)
        }
        Label {
            visible: !!section.source.reason
            text: section.source.reason || ""; color: Theme.muted
            Layout.fillWidth: true; wrapMode: Text.Wrap
        }
        Label {
            visible: !section.patch
            text: !section.source.surface ? "A mesh is required to generate a patch."
                  : section.draft.mode === "FILL" ? "Fill Region uses its own surface construction."
                  : "Initial root vertices controls the first enclosure."
            color: Theme.muted; Layout.fillWidth: true; wrapMode: Text.Wrap
        }
    }
}
