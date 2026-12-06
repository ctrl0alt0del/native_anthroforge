import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: manager
    objectName: "workspaceManager"
    visible: false; z: 200; width: Math.min(372, parent.width - 24)
    height: Math.min(parent.height - 76, content.implicitHeight + 2 * Theme.inset)
    x: parent.width - width - 12; y: 60
    color: Theme.panel; border.color: Theme.border; radius: Theme.radius + 3
    function open() { visible = true; forceActiveFocus() }
    function close() { visible = false }
    Keys.onEscapePressed: close()
    MouseArea { anchors.fill: parent; acceptedButtons: Qt.AllButtons }
    function toggle(field, key, add) {
        const values = App.runtime.state[field].filter(v => v !== key)
        if (add) values.push(key)
        const args = {}; args[field] = values; App.runtime.run("workspace.update", args)
    }
    ColumnLayout {
        id: content; anchors.fill: parent; anchors.margins: Theme.inset; spacing: Theme.gap
        RowLayout {
            Layout.fillWidth: true
            Label { text: "Workspace"; color: Theme.text; font.pixelSize: 16; font.weight: Font.DemiBold; Layout.fillWidth: true }
            ToolIcon { objectName: "closeWorkspace"; text: "Close workspace settings"; glyph: "close"; onClicked: manager.close() }
        }
        WorkspaceSelector { Layout.fillWidth: true }
        UiScrollView {
            id: scroll; Layout.fillWidth: true; Layout.fillHeight: true; Layout.preferredHeight: editor.implicitHeight
            clip: true; contentWidth: availableWidth
            StageEditor {
                id: editor; width: scroll.availableWidth; title: "Workspace"; modesName: "workspaceMode"
                choices: [{name:"View",icon:"sliders"}, {name:"Categories",icon:"eye",hint:"Visibility and picking"}, {name:"Members",icon:"mesh"}, {name:"Settings",icon:"inspect"}]
                ColumnLayout {
                    Layout.fillWidth: true; visible: editor.current === "View"
                    Label { text: "Mirror display"; color: Theme.muted }
                    UiCombo {
                        objectName: "workspaceMirrorDisplay"; Layout.fillWidth: true; model: ["Both sides", "Source only", "Mirror only"]
                        currentIndex: Math.max(0, ["BOTH","SOURCE","MIRROR"].indexOf(App.runtime.state.mirror_display))
                        onActivated: App.runtime.run("workspace.update",{mirror_display:["BOTH","SOURCE","MIRROR"][currentIndex]})
                    }
                    Label { text: "Visibility preset"; color: Theme.muted; Layout.topMargin: 6 }
                    UiCombo { objectName: "presentationPreset"; Layout.fillWidth: true; model: ["Choose preset…","All elements","Shape editing","Surface review","Attachment inspection"]; onActivated: { if(currentIndex) App.runtime.run("workspace.preset",{name:["","all","shape","surface","attachments"][currentIndex]}); currentIndex=0 } }
                }
                WorkspaceCategories { visible: editor.current === "Categories"; onToggled: (field,key,add) => manager.toggle(field,key,add) }
                ColumnLayout {
                    visible: editor.current === "Members"; Layout.fillWidth: true
                    Label { visible: !App.runtime.state.focused; text: "All objects included"; color: Theme.text }
                    UiButton { text: "Focus selection"; enabled: !!App.selection.selectedId && !App.selection.selectedData.is_construction && !App.selection.selectedData.is_control; onClicked: App.selection.focusSelection() }
                    UiField { id: search; Layout.fillWidth: true; visible: App.runtime.state.focused; placeholderText: "Find a member…" }
                    Repeater {
                        model: App.runtime.state.focused ? App.selection.treeRows.filter(row => row.name.toLowerCase().includes(search.text.toLowerCase())) : []
                        UiCheck { required property var modelData; text: modelData.name; checked: App.runtime.state.members.includes(modelData.id); onClicked: manager.toggle("members",modelData.id,checked) }
                    }
                }
                ColumnLayout {
                    visible: editor.current === "Settings"; Layout.fillWidth: true
                    Label { text: "Workspace name"; color: Theme.muted }
                    UiField { id: viewName; objectName: "workspaceName"; Layout.fillWidth: true; Binding { target: viewName; property: "text"; when: !viewName.activeFocus; value: App.runtime.state.workspaces[App.runtime.state.workspace] || "" } onEditingFinished: if(text.trim() && text.trim()!==App.runtime.state.workspaces[App.runtime.state.workspace]) App.runtime.run("workspace.update",{name:text.trim()}) }
                    RowLayout {
                        Label { text: "Display units"; color: Theme.muted; Layout.fillWidth: true }
                        UiHelp { explanation: "Changes displayed lengths only. Storage and API coordinates use metres." }
                        UiCombo { objectName: "displayUnits"; model: ["m","cm","mm"]; currentIndex: model.indexOf(App.runtime.state.display_units); onActivated: App.runtime.run("workspace.update",{display_units:currentText}) }
                    }
                    UiButton { text: "Remove workspace"; visible: App.runtime.state.workspace > 0; onClicked: App.runtime.run("workspace.remove",{index:App.runtime.state.workspace}) }
                }
            }
        }
    }
}
