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
    signal inspectRequested()
    Layout.fillWidth: true; spacing: Theme.gap
    enabled: !selected.readonly && !App.runtime.state.waiting
    UiSection {
        title: "Used by"; visible: !!panel.selected.users?.length
        Repeater {
            model: panel.selected.users || []
            UiButton { required property var modelData; text: modelData.name; glyph: "target"; hint: "Select " + modelData.name; flatStyle: true; alignLeft: true; Layout.fillWidth: true; onClicked: App.selection.select(modelData.id) }
        }
    }
    UiButton {
        text: "Create body from this guide…"; visible: panel.selected.kind === "CURVE"; Layout.fillWidth: true
        onClicked: shapes.popup()
        UiMenu {
            id: shapes
            Repeater {
                model: ["Box", "Cylinder", "Capsule"]
                UiMenuItem { required property string modelData; text: modelData; onTriggered: App.authoring.createBodyFromGuide(panel.selected.id,modelData.toUpperCase()) }
            }
        }
    }
    PrimitiveInspector { onInspectRequested: panel.inspectRequested(); visible: panel.selected.kind === "CURVE" || panel.selected.kind === "FIBER" }
    ImageInspector { id: imageInspector; visible: panel.selected.kind === "IMAGE" }
    SurfaceInspector { visible: ["SURFACE","MEMBRANE"].includes(panel.selected.kind) }
    PointInspector { item: panel.selected; visible: ["POINT","ANCHOR"].includes(panel.selected.kind) }
    FiberCreation { visible: panel.selected.kind==="CURVE"; curve: App.authoring.state.curves?.[0] || ({}) }
    UiSection { title: "Create tissue"; expanded: false; visible: App.selection.tissueAction.available || ["CURVE", "SURFACE", "POINT"].includes(panel.selected.kind)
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
    UiSection { title:"Transform & relationships"; stateKey:"construction/relationships"; expanded:false
    ObjectTransform { selected: panel.selected; visible: panel.selected.kind !== "ANCHOR" }
    UiCombo { Layout.fillWidth: true; model: panel.parents; textRole: "name"; valueRole: "id"; currentIndex: indexOfValue(panel.selected.parent || ""); hint: "Ordinary transform parent · preserves world placement"; onActivated: App.runtime.run("object.reparent",{target:panel.selected.id,parent:currentValue}) }
    UiCombo { enumLabels:true; visible: panel.selected.kind !== "IMAGE"; Layout.fillWidth: true; model: ["INHERIT", "LIVE", "ON_RELEASE", "MANUAL"]; currentIndex: Math.max(0,model.indexOf(panel.selected.update_mode)); onActivated: App.runtime.run("update_mode",{entity:panel.selected.id,mode:currentText}) }

    }
}
