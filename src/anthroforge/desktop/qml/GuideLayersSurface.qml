import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Pane {
    id: surface
    required property var layers
    required property string activeLayer
    required property bool emptySkeleton
    required property bool preview
    required property bool tissueStage
    readonly property var selected: layers.find(layer => layer.id === activeLayer) || ({})
    property bool showAllLayers: false
    readonly property bool abbreviated: layers.length > 2 && !!selected.id
    readonly property bool otherIssues: layers.some(l => l.id !== activeLayer && (l.reason || l.warnings?.length))
    signal choose(string layerId)
    signal rebuild(string layerId)
    signal togglePreview()
    Layout.fillWidth: true; padding: Theme.inset
    background: Rectangle { radius: Theme.radius + 3; color: "#263c40"; border.color: "#456065" }
    contentItem: ColumnLayout {
        spacing: 3
        RowLayout {
            Layout.fillWidth: true; spacing: Theme.gap
            Image { source: "icons/guide-layers.svg"; sourceSize: Qt.size(24,24) }
            Label {
                Layout.fillWidth: true
                Layout.minimumWidth: 0
                wrapMode: Text.WordWrap
                text: surface.tissueStage ? "Drawing surface" : "Guide surface"
                color: "#b6d6d3"; font.weight: Font.DemiBold
            }
            ToolIcon {
                objectName: "previewGuideSurface"; checked: surface.preview; implicitWidth: 30; implicitHeight: 29
                glyph: checked ? "eye" : "eye-off"; text: checked ? "Hide guide preview" : "Preview guide surface"
                Accessible.checkable: true; Accessible.checked: checked
                onClicked: surface.togglePreview()
            }
        }
        Label {
            visible: !surface.activeLayer; wrapMode: Text.Wrap; Layout.fillWidth: true
            text: "Choose a checkpoint to resume drawing."; color: Theme.accent
        }
        Repeater {
            model: surface.layers
            RowLayout {
                id: row
                required property var modelData
                readonly property bool selected: modelData.id === surface.activeLayer
                readonly property string name: (modelData.number + 1) + " · " + modelData.label
                readonly property string status: modelData.state.charAt(0).toUpperCase() + modelData.state.slice(1)
                readonly property string details: [modelData.reason || ""].concat((modelData.warnings || []).map(w => "Volume overlap: " + w.names.join(", "))).filter(Boolean).join("\n")
                visible: !surface.abbreviated || surface.showAllLayers || row.selected
                Layout.fillWidth: true
                ItemDelegate {
                    id: layer; objectName: "guideLayer_" + row.modelData.id; Layout.fillWidth: true; Layout.minimumWidth: 0
                    leftPadding: Theme.gap; rightPadding: Theme.gap; topPadding: 5; bottomPadding: 5
                    Accessible.name: row.name + ", " + row.status; Accessible.role: Accessible.RadioButton
                    Accessible.checked: row.selected; highlighted: row.selected
                    focusPolicy: surface.layers.length > 1 ? Qt.StrongFocus : Qt.NoFocus
                    onClicked: if (!row.selected) { surface.choose(row.modelData.id); surface.showAllLayers = false }
                    background: Rectangle {
                        color: layer.hovered && surface.layers.length > 1 ? "#365457" : surface.layers.length > 1 ? "#1e3034" : "transparent"
                        radius: Theme.radius; border.color: layer.visualFocus ? Theme.focus : "transparent"
                        Rectangle {
                            x: 1; y: 6; height: parent.height - 12; width: 3; radius: 1
                            visible: row.selected && surface.layers.length > 1; color: "#92d2c7"
                        }
                    }
                    contentItem: ColumnLayout {
                        spacing: 2
                        Label {
                            Layout.fillWidth: true; wrapMode: Text.Wrap; text: row.name; font.pixelSize: row.selected ? 17 : 14; font.weight: Font.DemiBold
                            color: row.selected ? Theme.text : Theme.muted
                        }
                        Label {
                            Layout.fillWidth: true; wrapMode: Text.Wrap
                            text: surface.emptySkeleton && row.modelData.number === 0 && !row.modelData.asset && row.modelData.state === "waiting" && !row.modelData.reason
                                ? "Create a skeleton primitive to build this checkpoint."
                                : (row.modelData.pending_removal ? "Pending removal" : row.status)
                                  + (row.modelData.route ? " · " + row.modelData.route : "")
                                  + (row.modelData.revision ? " · r" + row.modelData.revision : "")
                            color: row.modelData.current ? "#acd8ca" : Theme.accent
                        }
                        Label { Layout.fillWidth: true; wrapMode: Text.Wrap; visible: !!text; text: row.details; color: Theme.text }
                    }
                }
                ToolIcon {
                    objectName: "rebuildGuide_" + row.modelData.id; text: "Rebuild " + row.name.toLowerCase()
                    glyph: "rebuild"; implicitWidth: 30; onClicked: surface.rebuild(row.modelData.id)
                }
            }
        }
        UiButton {
            objectName: "otherGuideLayers"; visible: surface.abbreviated; flatStyle: true; alignLeft: true; Layout.fillWidth: true
            glyph: surface.showAllLayers ? "chevron-down" : "chevron-right"
            text: (surface.showAllLayers ? "Hide other checkpoints" : "Other checkpoints (" + (surface.layers.length-1) + ")")
                + (surface.otherIssues && !surface.showAllLayers ? " · review" : "")
            onClicked: surface.showAllLayers = !surface.showAllLayers
        }
        Label { visible: !surface.layers.length; text: "No checkpoints"; color: Theme.text; Layout.fillWidth: true }
    }
}
