import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property string page
    readonly property var selected: App.selection.selectedData
    readonly property bool dialogVisible: imageInspector.dialogVisible
    readonly property var parents: { const revision=App.runtime.state.revision; const selected=App.selection.selectedId; return App.construction.ordinaryParents(); }
    signal deleteRequested(string entity)
    signal guideRequested()
    signal branchRequested()
    signal inspectRequested()
    Layout.fillWidth: true; spacing: Theme.gap
    enabled: !selected.readonly && !App.runtime.state.waiting
    UiSection {
        title: "Used by"; visible: panel.page === "Bindings" && !!panel.selected.users?.length
        Repeater {
            model: panel.selected.users || []
            UiButton { required property var modelData; text: modelData.name; glyph: "target"; hint: "Select " + modelData.name; flatStyle: true; alignLeft: true; Layout.fillWidth: true; onClicked: App.selection.select(modelData.id) }
        }
    }
    ColumnLayout {
        Layout.fillWidth: true; visible: panel.page === "Geometry"
        ImageInspector { id: imageInspector; visible: panel.selected.kind === "IMAGE" }
        SurfaceInspector { visible: ["SURFACE","MEMBRANE"].includes(panel.selected.kind) && !panel.selected.direct_membrane }
        Loader {
            Layout.fillWidth: true
            active: !!panel.selected.direct_membrane && App.drawingTools.state.mode !== "GUIDE_PAINT"
                && !App.drawingTools.state.membrane?.review?.away
            sourceComponent: Component { MembranePanel {} }
        }
        PointInspector { item: panel.selected; visible: ["POINT","ANCHOR"].includes(panel.selected.kind) }
    }
    ColumnLayout { Layout.fillWidth: true; visible: panel.page === "Create tissue"
        TissueCreate { selected: panel.selected; visible: App.selection.tissueAction.available || false }
        Label {
            visible: ["CURVE", "SURFACE", "POINT"].includes(panel.selected.kind) && !App.selection.tissueAction.available
            Layout.fillWidth: true; color: Theme.muted; wrapMode: Text.WordWrap
            text: App.selection.tissueAction.reason || ""
        }
        UiButton {
            text: "Open Guide"; Layout.fillWidth: true
            visible: ["CURVE", "SURFACE", "POINT"].includes(panel.selected.kind) && App.selection.tissueAction.route === "GUIDE"
            onClicked: panel.guideRequested()
        }

    }
    ColumnLayout { Layout.fillWidth: true; visible: panel.page === "Transform"
        ObjectTransform { selected: panel.selected; visible: panel.selected.kind !== "ANCHOR" }
        Label { text: "Parent"; color: Theme.muted }
        UiCombo { Layout.fillWidth: true; model: panel.parents; textRole: "name"; valueRole: "id"; currentIndex: indexOfValue(panel.selected.parent || ""); hint: "Ordinary transform parent · preserves world placement"; onActivated: App.runtime.run("object.reparent",{target:panel.selected.id,parent:currentValue}) }
        Label { visible: panel.selected.kind !== "IMAGE"; text: "Update mode"; color: Theme.muted }
        UiCombo { enumLabels:true; visible: panel.selected.kind !== "IMAGE"; Layout.fillWidth: true; model: ["INHERIT", "LIVE", "ON_RELEASE", "MANUAL"]; currentIndex: Math.max(0,model.indexOf(panel.selected.update_mode)); onActivated: App.runtime.run("update_mode",{entity:panel.selected.id,mode:currentText}) }

    }
}
