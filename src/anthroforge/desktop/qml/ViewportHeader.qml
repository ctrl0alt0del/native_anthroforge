import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: header
    required property var viewport
    signal manageRequested()
    signal imageRequested()
    signal overlaysRequested()
    signal transformRequested(string mode)
    color: Theme.chrome; implicitHeight: layout.implicitHeight + 2 * Theme.compactGap
    Rectangle { width: parent.width; height: 1; anchors.bottom: parent.bottom; color: Theme.divider }
    GridLayout {
        id: layout; anchors.fill: parent; anchors.margins: Theme.compactGap; anchors.leftMargin: Theme.inset; anchors.rightMargin: Theme.inset
        columns: header.width < 500 ? 1 : 2; columnSpacing:Theme.gap; rowSpacing:Theme.compactGap
        RowLayout {
            Layout.fillWidth:true; spacing:Theme.compactGap
            WorkspaceSelector {
                Layout.fillWidth: true; Layout.minimumWidth: 110
                Layout.preferredWidth: 220; Layout.maximumWidth: 290
            }
            ToolIcon { objectName:"manageWorkspace"; glyph:"more"; flatStyle:true; hint:"Manage workspaces"; enabled:!App.runtime.state.waiting && !App.runtime.state.editing; onClicked:header.manageRequested() }
            ToolIcon { objectName:"focusSelection"; glyph:"target"; flatStyle:true; hint:"Focus selected anatomy and descendants"; enabled:!!App.selection.selectedId && !App.selection.selectedData.is_construction && !App.selection.selectedData.is_control && !App.runtime.state.waiting; onClicked:App.selection.focusSelection() }
            Item { Layout.fillWidth: true }
        }
        RowLayout {
            Layout.fillWidth: true; spacing: Theme.compactGap
            Item { Layout.fillWidth: true; visible: layout.columns > 1 }
            ToolIcon { objectName:"addWorldImage"; glyph:"image"; flatStyle:true; hint:"Add a world reference image"+(header.viewport.imageAlignmentAxis ? " · "+header.viewport.imageAlignmentAxis+" alignment" : ""); enabled:!App.runtime.state.waiting && !App.runtime.state.editing; onClicked:header.imageRequested() }
            ToolIcon { glyph:"projection"; text:header.viewport.orthographic ? "Orthographic" : "Perspective"; flatStyle:true; hint:"Switch projection · 5"; onClicked:header.viewport.orthographic=!header.viewport.orthographic }
            ToolIcon { glyph:"frame"; flatStyle:true; hint:"Frame selected · F"; onClicked:App.viewport.frameSelection() }
            Item { Layout.fillWidth:true; visible: layout.columns === 1 }
            ToolIcon {
                glyph: "sliders"; objectName: "viewOptions"; text: "View options"; flatStyle: true
                onClicked: viewOptions.open()
                UiMenu {
                    id: viewOptions
                    UiMenuItem { objectName: "viewX"; text: "Right"; shortcutHint: header.viewport.keyboard.shortcut("viewX"); onTriggered: header.viewport.setView("Right") }
                    UiMenuItem { objectName: "viewY"; text: "Front"; shortcutHint: header.viewport.keyboard.shortcut("viewY"); onTriggered: header.viewport.setView("Front") }
                    UiMenuItem { objectName: "viewZ"; text: "Top"; shortcutHint: header.viewport.keyboard.shortcut("viewZ"); onTriggered: header.viewport.setView("Top") }
                    UiMenuItem { objectName: "restoreView"; text: "Restore view"; enabled: header.viewport.canRestoreView; onTriggered: header.viewport.restoreView() }
                    UiMenuItem { objectName: "sceneCurves"; text: "Show scene curves"; checkable: true; checked: header.viewport.sceneCurves; onTriggered: header.viewport.toggleSceneCurves() }
                    UiMenuItem { text: "Reference grid"; checkable: true; checked: header.viewport.gridVisible; onTriggered: header.viewport.gridVisible = checked }
                    UiMenuItem { objectName: "xrayToggle"; text: "X-ray"; checkable: true; checked: header.viewport.xray; onTriggered: header.viewport.xray = checked }
                    UiMenuItem { text: "Named cameras"; onTriggered: header.viewport.openInspection("cameras") }
                    UiMenuItem { text: "Overlays…"; onTriggered: header.overlaysRequested() }
                }
            }
        }
        RowLayout {
            Layout.columnSpan: layout.columns
            Layout.fillWidth: true; spacing: Theme.compactGap
            visible: header.viewport.transformAvailable && !header.viewport.measuring
            Repeater {
                model: [{name:"Move", icon:"move", command:"grab"},
                        {name:"Rotate", icon:"rotate", command:"turn"},
                        {name:"Scale", icon:"scale", command:"resize"}]
                ToolIcon {
                    required property var modelData
                    objectName: "tool" + modelData.name
                    text: modelData.name; glyph: modelData.icon; flatStyle: true
                    checked: header.viewport.toolMode === modelData.name
                    hint: modelData.name + " gizmo · " + header.viewport.keyboard.shortcut(modelData.command) + " for mouse transform"
                    onClicked: header.transformRequested(modelData.name)
                }
            }
            Item { Layout.fillWidth: true }
        }
    }
}
