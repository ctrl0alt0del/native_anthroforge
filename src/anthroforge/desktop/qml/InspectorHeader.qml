import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: header
    objectName: "inspectorHeader"
    readonly property var selected: App.selection.selectedData
    readonly property string category: selected.is_tissue ? "TISSUE" : selected.kind || (selected.is_control ? "CONTROL" : "SCP")
    property string page: "Shape"
    property bool guideActive: false
    readonly property bool objectPage: page === "Shape" || page === "Inspect"
    readonly property bool drawing: App.drawingTools.state.active
    readonly property string heading: guideActive ? "Guide layers" : drawing ? "Tool settings"
        : ({Shape:"Properties", Shortcuts:"Model controls", Inspect:"Selection details", Guide:"Guide layers", Skin:"Final skin"})[page]
    property bool shortcuts: page === "Shortcuts"
    onShortcutsChanged: if(shortcuts !== (page==="Shortcuts")) choose(shortcuts ? "Shortcuts" : "Shape")
    onPageChanged: shortcuts=page==="Shortcuts"
    onCategoryChanged: if(objectPage) page=rememberedObjectPage()
    Component.onCompleted: page=rememberedObjectPage()
    function rememberedObjectPage() { return selected.id && App.workbench.page(category) === "Inspect" ? "Inspect" : "Shape"; }
    function choose(value) {
        page = value;
        if (objectPage) App.workbench.setPage(category, value);
    }
    Connections { target: App.shortcutPanel; function onRevealRequested() { header.choose("Shortcuts"); } }
    Layout.fillWidth: true; spacing: 6
    RowLayout {
        Layout.fillWidth: true
        Layout.leftMargin: Theme.inset; Layout.rightMargin: Theme.inset; Layout.topMargin: Theme.inset
        Label { text: header.heading; color: Theme.text; font.pixelSize: 13; font.weight: Font.DemiBold; Layout.fillWidth: true }
        UiButton {
            objectName: "shapePage"; text: "Back to Properties"; flatStyle: true
            visible: header.page !== "Shape" && !header.drawing
            onClicked: header.choose("Shape")
        }
        UiButton {
            objectName: "inspectPage"; text: "Details"; flatStyle: true
            visible: !!header.selected.id && header.page === "Shape" && !header.drawing
            onClicked: header.choose("Inspect")
        }
    }
    Rectangle {
        Layout.fillWidth: true; Layout.preferredHeight: 1
        Layout.leftMargin: Theme.inset; Layout.rightMargin: Theme.inset
        color: Theme.divider
    }
    Label {
        objectName:"inspectorObjectTitle"; visible:!!header.selected.id && header.objectPage && !header.drawing; text:header.selected.name || ""; color:Theme.text; font.pixelSize:18; font.weight:Font.DemiBold
        Layout.fillWidth:true; wrapMode:Text.Wrap; maximumLineCount:2; elide:Text.ElideRight
        Layout.leftMargin:Theme.inset; Layout.rightMargin:Theme.inset; Layout.topMargin:Theme.inset
        HoverHandler { id:nameHover }
        ToolTip.visible:nameHover.hovered && truncated; ToolTip.text:text; ToolTip.delay:500
    }
    Label { text:DisplayNames.label(header.category)+(header.selected.readonly ? " · Read-only" : ""); visible:!!header.selected.id && header.objectPage && !header.drawing; color:Theme.muted; Layout.fillWidth:true; Layout.leftMargin:Theme.inset; Layout.rightMargin:Theme.inset }
    UiButton { objectName:"selectMirrorSource"; text:"Select source"; visible:!!header.selected.mirror_source && header.objectPage && !header.drawing; Layout.fillWidth:true; Layout.leftMargin:Theme.inset; Layout.rightMargin:Theme.inset; onClicked:App.selection.select(header.selected.mirror_source) }
}
