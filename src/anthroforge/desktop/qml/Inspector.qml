import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs

UiScrollView {
    id: inspector
    readonly property alias highlightedPiece: bodyInspector.highlightedPiece
    readonly property alias body: bodyInspector
    readonly property bool hasDraftSettings: !!App.skinPanel.state.contributor?.draft?.configurable && App.skinPanel.state.draft_settings?.backend === "AVBD"
    readonly property alias tissue: tissue
    property var selected: App.selection.selectedData
    readonly property string constructionTopic: ({IMAGE:"Reference image", SURFACE:"Surface", MEMBRANE:"Surface", POINT:"Point", ANCHOR:"Anchor"})[selected.kind] || ""
    property string category: ""
    onCategoryChanged: if(contentItem) contentItem.contentY=0
    readonly property var attachment: selected.attachment || {}
    readonly property var candidates: App.selection.sceneChoices.parents
    readonly property bool dialogVisible: colorDialog.visible || constructionInspector.dialogVisible
    signal deleteRequested(string entity)
    signal inspectRequested()
    signal controlsRequested()
    property bool collapsed: false
    property string requestedTopic: ""
    readonly property bool detailed: !!selectedKey && !!componentPage && !collapsed
    onComponentPageChanged: if (contentItem) contentItem.contentY = 0
    onDetailedChanged: if (contentItem) contentItem.contentY = 0
    required property string componentPage
    readonly property string selectedKey: selected.id || ""
    onSelectedKeyChanged: { requestedTopic = ""; collapsed = false; if (contentItem) contentItem.contentY = 0 }
    signal guideRequested()
    signal contributorRequested()
    signal branchRequested()
    clip: true; contentWidth: availableWidth
    function setAttachment(key, value) {
        const options = {entity:selected.id};
        options[key] = value;
        App.runtime.run("scp.attachment",options);
    }
    ColumnLayout {
        width: inspector.availableWidth; spacing: Theme.sectionGap
        ColumnLayout {
            visible: !inspector.selected.id; Layout.fillWidth: true; Layout.topMargin: 45; spacing: 12
            Image { source: "icons/target.svg"; sourceSize: Qt.size(28,28); opacity: .4; Layout.alignment: Qt.AlignHCenter }
            Label { text: "Nothing selected"; font.pixelSize: 15; color: Theme.text; Layout.alignment: Qt.AlignHCenter }
            Label { text: "Select an object in the viewport or outliner to edit its properties."; color: Theme.muted; wrapMode: Text.WordWrap; horizontalAlignment: Text.AlignHCenter; Layout.fillWidth: true }
        }
        PrimitiveInspector {
            id: bodyInspector; page: inspector.componentPage
            visible: inspector.detailed && (!!inspector.selected.primitive || !!item.standalone) && subjects.includes(page)
            enabled: !inspector.selected.readonly && !App.runtime.state.waiting
            onInspectRequested: inspector.inspectRequested()
        }
        Label { visible: !!inspector.selected.readonly; text: inspector.selected.mirror_source ? "Mirrored instance · read-only" : "Outside this workspace · read-only"; color: Theme.accent; wrapMode: Text.WordWrap; Layout.fillWidth: true }
        UiSection {
            title: "Mirrored attachments"; visible: inspector.detailed && ["Bindings","Source & settings"].includes(inspector.componentPage) && !!inspector.selected.mirror_source
            Repeater {
                model: inspector.selected.mirror_source ? App.mirrors.mirrorBindings(inspector.selected.id) : []
                UiDetail {
                    required property var modelData
                    label: modelData.binding
                    value: modelData.status === "mapped" ? "Retained counterpart binding" : modelData.error
                }
            }
        }
        ColumnLayout {
            visible: inspector.detailed && !!inspector.selected.id && !inspector.selected.is_control && !inspector.selected.is_construction && !inspector.selected.is_tissue
            enabled: !inspector.selected.readonly && !App.runtime.state.waiting
            Layout.fillWidth: true; spacing: Theme.gap
            UiButton { text: "Model controls affecting this object"; visible: inspector.componentPage === "Bindings"; flatStyle: true; onClicked: inspector.controlsRequested() }
            UiButton {
                visible: inspector.componentPage === "Bindings" && !!inspector.selected.parent
                text: "Parent · " + (App.selection.objectRecord(inspector.selected.parent || "").name || ""); flatStyle: true
                onClicked: App.selection.select(inspector.selected.parent)
            }
            ColumnLayout {
                Layout.fillWidth: true; visible: inspector.componentPage === "Guide surface" && inspector.hasDraftSettings
                Label { text: DisplayNames.label(App.skinPanel.state.contributor?.draft?.mode || "Inherited"); color: Theme.muted }
                UiButton { text: "Edit guide contribution…"; onClicked: inspector.contributorRequested() }
            }
            UiSection {
                id: scpTransform
                title: "World transform"; visible: inspector.componentPage === "Transform"; objectName: "transformSection"
                Repeater {
                    model: ["Position · "+App.runtime.state.display_units, "Rotation · °", "Scale"]
                    delegate: ColumnLayout {
                        required property int index
                        required property string modelData
                        property int groupIndex: index
                        Layout.fillWidth: true; spacing: 5
                        Label { text: modelData; color: Theme.muted; font.pixelSize: 11 }
                        RowLayout {
                            spacing: 4
                            Repeater {
                                model: 3
                                delegate: UiNumberField {
                                    id: numericField
                                    required property int index
                                    property int component: groupIndex*3+index
                                    readonly property real unitFactor: groupIndex===0 ? App.runtime.state.unit_factor : 1
                                    objectName: "transform" + component
                                    propertyReference: ({target: inspector.selected.id || "",
                                        path: ["transform", ["position", "rotation", "scale"][groupIndex]], component: index})
                                    Layout.fillWidth: true; Layout.preferredWidth: 65; Layout.minimumWidth: 50
                                    leftPadding: 23; rightPadding: propertyState.driver ? 22 : 4
                                    Accessible.name: ["Position","Rotation","Scale"][groupIndex] + " " + ["X","Y","Z"][index]
                                    value: inspector.selected.trs ? Number(inspector.selected.trs[component])/unitFactor : 0
                                    step: groupIndex===0 ? .001/unitFactor : groupIndex===1 ? 1 : .01
                                    Text { x: 7; anchors.verticalCenter: parent.verticalCenter; text: ["X","Y","Z"][numericField.index]; color: Theme.axes[numericField.index]; font.pixelSize: 11; font.bold: true }
                                    onEdited: number => {
                                        if (!inspector.selected.trs) return;
                                        const values = inspector.selected.trs.slice();
                                        values[component] = number*unitFactor;
                                        App.runtime.run("scp.transform",{entity:inspector.selected.id,values:values});
                                    }
                                }
                            }
                        }
                    }
                }
            }
            StageEditor {
                id: attachmentEditor; title: "Attachment"; modesName: "attachmentMode"
                choices: [{name:"Anchors",icon:"target"},{name:"Follow rotation",icon:"rotate"},{name:"Parent",icon:"chain"}]
                visible: inspector.componentPage === "Bindings" && !!inspector.selected.parent
                ColumnLayout {
                    Layout.fillWidth: true; visible: attachmentEditor.current === "Parent"
                    MirrorSharing { source: inspector.selected.id || ""; binding: "attachment" }
                    Label { text: "Parent object"; color: Theme.muted }
                    UiCombo {
                        Layout.fillWidth: true; model: inspector.candidates; textRole: "name"; valueRole: "id"
                        currentIndex: model.findIndex(row => row.id === (inspector.attachment.parent_instance ? "mirror/"+inspector.attachment.parent_instance+"/"+inspector.selected.parent : inspector.selected.parent || ""))
                        hint: "Changing parent preserves the current world pose"
                        onActivated: App.runtime.run("scp.reparent",{entity:inspector.selected.id,parent:currentValue})
                    }
                }
                ColumnLayout {
                    Layout.fillWidth: true; visible: attachmentEditor.current === "Anchors"
                    Label { text: "Parent anchor"; color: Theme.muted; font.pixelSize: 11 }
                    UiCombo {
                        Layout.fillWidth: true; model: ["Nearest surface", "Object origin"]
                        currentIndex: Math.max(0,["SURFACE_NEAREST","OBJECT_ORIGIN"].indexOf(inspector.attachment.parent_mode))
                        onActivated: inspector.setAttachment("parent_mode",["SURFACE_NEAREST","OBJECT_ORIGIN"][currentIndex])
                    }
                    Label { text: "Child anchor"; color: Theme.muted; font.pixelSize: 11 }
                    UiCombo {
                        id: childMode; Layout.fillWidth: true; model: ["Face center", "Nearest vertex", "Object origin"]
                        property var codes: ["FACE_CENTER","VERTEX_NEAREST","OBJECT_ORIGIN"]
                        currentIndex: Math.max(0,codes.indexOf(inspector.attachment.child_mode))
                        onActivated: inspector.setAttachment("child_mode",codes[currentIndex])
                    }
                    RowLayout {
                        enabled: childMode.currentIndex !== 2
                        UiButton { text: "Clear"; hint: "Remove permanent face and vertex locks"; onClicked: App.runtime.run("scp.attachment",{entity:inspector.selected.id,face_lock:-1,vertex_lock:-1}) }
                    }
                    Label {
                        text: inspector.attachment.face_lock >= 0 ? "Locked to face " + inspector.attachment.face_lock : inspector.attachment.vertex_lock >= 0 ? "Locked to vertex " + inspector.attachment.vertex_lock : "Anchor chosen automatically"
                        color: Theme.muted; font.pixelSize: 11
                    }
                }
                ColumnLayout {
                    Layout.fillWidth: true; visible: attachmentEditor.current === "Follow rotation"
                    UiCheck { text: "Follow parent rotation"; checked: inspector.attachment.follow_rotation || false; onClicked: inspector.setAttachment("follow_rotation",checked) }
                    UiCombo {
                        Layout.fillWidth: true; model: ["Automatic rotation", "Stable surface", "Deformation flow"]
                        currentIndex: Math.max(0,["AUTO","STABLE_SURFACE","DEFORMATION_FLOW"].indexOf(inspector.attachment.strategy))
                        onActivated: inspector.setAttachment("strategy",["AUTO","STABLE_SURFACE","DEFORMATION_FLOW"][currentIndex])
                    }
                    RowLayout {
                        UiButton { text: "Recapture"; Layout.fillWidth: true; hint: "Rebuild the attachment from the current pose"; onClicked: App.runtime.run("scp.recapture",{entity:inspector.selected.id}) }
                        UiButton { text: "Origin to anchor"; hint: "Move the origin while preserving mesh position"; onClicked: App.runtime.run("scp.origin",{entity:inspector.selected.id}) }
                    }
                }
            }
            ColumnLayout {
                Layout.fillWidth: true; visible: inspector.componentPage === "Display & evaluation"
                RowLayout {
                    Rectangle { implicitWidth: 24; implicitHeight: 24; radius: 4; color: inspector.selected.color || "#72b8ad"; border.color: Theme.border }
                    UiButton { text: "Object color…"; Layout.fillWidth: true; onClicked: { colorDialog.selectedColor = inspector.selected.color; colorDialog.open(); } }
                }
                Label { text: "Update mode"; color: Theme.muted; font.pixelSize: 11 }
                UiCombo {
                    Layout.fillWidth: true; model: ["Use project setting", "Live", "On release", "Manual"]
                    currentIndex: Math.max(0,["INHERIT","LIVE","ON_RELEASE","MANUAL"].indexOf(inspector.selected.update_mode))
                    onActivated: App.runtime.run("update_mode",{entity:inspector.selected.id,mode:["INHERIT","LIVE","ON_RELEASE","MANUAL"][currentIndex]})
                }
            }
        }
        ControlInspector { page: inspector.componentPage; onDeleteRequested: entity => inspector.deleteRequested(entity); visible: inspector.detailed && !!inspector.selected.is_control; enabled: !inspector.selected.readonly && !App.runtime.state.waiting }
        ConstructionInspector { page: inspector.componentPage === inspector.constructionTopic ? "Geometry" : inspector.componentPage; id: constructionInspector; onInspectRequested: inspector.inspectRequested(); onBranchRequested: inspector.branchRequested(); onGuideRequested: inspector.guideRequested(); onDeleteRequested: entity => inspector.deleteRequested(entity); visible: inspector.detailed && !!inspector.selected.is_construction; enabled: !inspector.selected.readonly && !App.runtime.state.waiting }
        TissueInspector { page: inspector.componentPage; id: tissue; visible: inspector.detailed && !!inspector.selected.is_tissue; enabled: !inspector.selected.readonly && !App.runtime.state.waiting }
        ColumnLayout { visible: inspector.detailed && ["Bindings","Source & settings"].includes(inspector.componentPage); Layout.fillWidth: true; MirrorSettings { Layout.fillWidth: true } }
        UiNotice { text: inspector.selected.error || ""; error: true }
        Item { implicitHeight: 8 }
    }
    ColorDialog { id: colorDialog; title: "Object color"; onAccepted: App.runtime.run("scp.color",{entity:inspector.selected.id,value:selectedColor.toString()}) }
}
