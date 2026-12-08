import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: drawer
    property string report: "Selection"
    readonly property var shortcut: App.shortcutPanel.editing
    readonly property string title: report === "Skin" ? "Final skin report" : report === "Fit" ? "Fit accuracy" : report === "Shortcut" ? shortcut.details.label || "Shortcut" : "Selection details · " + (App.selection.selectedData.name || "No selection")
    readonly property string shortcutKey: shortcut.details.id || ""
    onShortcutKeyChanged: if (visible && report === "Shortcut" && !shortcutKey) closed()
    signal closed()
    function showBlockers() { inspection.showBlockers() }
    color: Theme.panel
    ColumnLayout {
        anchors.fill: parent; anchors.margins: Theme.inset; spacing: Theme.gap
        RowLayout {
            Layout.fillWidth: true
            Label {
                text: drawer.title
                Layout.fillWidth: true; font.weight: Font.DemiBold; color: Theme.text; elide: Text.ElideMiddle
            }
            ToolIcon { objectName: "closeEvidence"; glyph: "close"; text: "Close"; onClicked: drawer.closed() }
        }
        InspectionPane { id: inspection; objectName: "inspectionPane"; visible: drawer.report === "Selection"; Layout.fillWidth: true; Layout.fillHeight: true }
        ShortcutInspection {
            objectName: "shortcutInspection"; visible: drawer.report === "Shortcut" && !!drawer.shortcut.details.id
            adapter: drawer.shortcut.inspectionView; Layout.fillWidth: true; Layout.fillHeight: true
        }
        UiScrollView {
            id: reports; visible: drawer.report === "Fit" || drawer.report === "Skin"; Layout.fillWidth: true; Layout.fillHeight: true; contentWidth: availableWidth
            ColumnLayout {
                width: reports.availableWidth
                SkinReports { visible: drawer.report === "Skin"; reports: App.skinPanel.state.reports || ({}); expanded: true }
                FitAccuracy { visible: drawer.report === "Fit" }
            }
        }
    }
}
