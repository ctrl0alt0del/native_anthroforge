import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: browser
    required property var keyboard
    required property bool tissueStage
    signal importRequested()
    signal deleteRequested(string entity)
    property alias currentIndex: tabs.currentIndex
    readonly property string selected: App.selection.selectedId
    spacing: Theme.gap
    onSelectedChanged: Qt.callLater(revealSelection)
    function revealSelection() {
        if (!selected) return
        const item = App.selection.selectedData
        const construction = item.is_construction || item.is_control
        if (!construction && !!item.is_tissue !== tissueStage) anatomy.allAnatomy = true
        tabs.setCurrentIndex(construction ? 1 : 0)
    }
    UiTabBar {
        id: tabs
        objectName: "objectTabs"
        Layout.fillWidth: true
        UiTabButton { objectName: "anatomyTab"; text: anatomy.allAnatomy ? "Anatomy" : browser.tissueStage ? "Tissues" : "Skeleton"; hint: "Anatomy for this stage" }
        UiTabButton { objectName: "constructionTab"; text: "Construction"; hint: "Curves, fibers, surfaces and reference images" }
    }
    StackLayout {
        Layout.fillWidth: true; Layout.fillHeight: true
        currentIndex: browser.currentIndex
        Outliner { id: anatomy; tissueStage: browser.tissueStage; onImportRequested: browser.importRequested(); onDeleteRequested: entity => browser.deleteRequested(entity) }
        Construction { keyboard: browser.keyboard }
    }
}
