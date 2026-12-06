import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    readonly property var selected: App.selection.selectedData
    readonly property bool dialogVisible: imageInspector.dialogVisible
    readonly property var parents: { const revision=App.runtime.state.revision; const selected=App.selection.selectedId; return App.construction.ordinaryParents(); }
    signal deleteRequested(string entity)
    signal guideRequested()
    signal branchRequested()
    Layout.fillWidth: true; spacing: Theme.gap
    enabled: !selected.readonly && !App.runtime.state.waiting
    NameEdit {
        Layout.fillWidth: true; Accessible.name: "Construction object name"
        targetId: panel.selected.is_construction ? panel.selected.id : ""
        modelName: panel.selected.name || ""
        onRenameRequested: (target, name) => App.selection.rename(target, name, "object")
    }
    PrimitiveInspector { visible: panel.selected.kind === "CURVE" || panel.selected.kind === "FIBER" }
    ImageInspector { id: imageInspector; visible: panel.selected.kind === "IMAGE" }
    SurfaceInspector { visible: ["SURFACE","MEMBRANE"].includes(panel.selected.kind) }
    PointInspector { item: panel.selected; visible: ["POINT","ANCHOR"].includes(panel.selected.kind) }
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
    UiButton {
        text: "Branch from curve"; visible: panel.selected.kind === "CURVE"
        Layout.fillWidth: true; onClicked: panel.branchRequested()
    }
    FiberCreation { visible: panel.selected.kind==="CURVE"; curve: App.authoring.state.curves?.[0] || ({}) }
    Label { visible: !!panel.selected.users?.length; text: "Used by: "+(panel.selected.users || []).map(u=>u.name).join(", "); color: Theme.muted; Layout.fillWidth: true; wrapMode: Text.WordWrap }
    UiSection { title:"Transform & relationships"; stateKey:"construction/relationships"; expanded:false
    ObjectTransform { selected: panel.selected; visible: panel.selected.kind !== "ANCHOR" }
    UiCombo { Layout.fillWidth: true; model: panel.parents; textRole: "name"; valueRole: "id"; currentIndex: indexOfValue(panel.selected.parent || ""); hint: "Ordinary transform parent · preserves world placement"; onActivated: App.runtime.run("object.reparent",{target:panel.selected.id,parent:currentValue}) }
    UiCombo { enumLabels:true; visible: panel.selected.kind !== "IMAGE"; Layout.fillWidth: true; model: ["INHERIT", "LIVE", "ON_RELEASE", "MANUAL"]; currentIndex: Math.max(0,model.indexOf(panel.selected.update_mode)); onActivated: App.runtime.run("update_mode",{entity:panel.selected.id,mode:currentText}) }
    UiButton { text: "Delete construction object"; Layout.fillWidth: true; onClicked: panel.deleteRequested(panel.selected.id) }

    }
}
