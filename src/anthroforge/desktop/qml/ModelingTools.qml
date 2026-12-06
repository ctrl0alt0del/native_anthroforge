import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: dock
    required property var strip
    readonly property var viewport: strip.viewport
    readonly property var editor: strip.editor
    readonly property bool hasGuide: !!editor.curves?.length
    spacing: Theme.gap
    Label { text: "Modeling tools"; color: Theme.text; font.pixelSize: 16; font.weight: Font.DemiBold; Layout.rightMargin: 8 }
    UiButton {
        objectName: "dockDrawCurve"; text: "Draw curve"; glyph: "curve-add"
        enabled: !App.runtime.state.waiting; primary: !dock.strip.hasTools
        onClicked: dock.strip.beginDrawing("POINTS")
    }
    UiButton {
        objectName: "dockAddPrimitive"; text: "Add primitive"; glyph: "mesh"
        enabled: !App.runtime.state.waiting; onClicked: dock.viewport.createRequested()
    }
    Rectangle { visible: dock.strip.hasTools || dock.strip.splitComplete; implicitWidth: 1; implicitHeight: 25; color: Theme.border }
    UiButton {
        objectName: "editPrimitive"; visible: dock.strip.hasTools
        text: dock.editor.standalone ? "Edit curve" : dock.editor.kind === "LATTICE" ? "Edit cage points" : dock.hasGuide ? "Edit guide" : "Edit vertices"
        glyph: dock.editor.kind === "LATTICE" ? "grid" : "curve-points"; primary: true
        onClicked: dock.strip.editSelection()
    }
    UiButton {
        objectName: "startSplitTool"; text: "Split"; visible: dock.editor.primitive?.kind === "BODY"
        enabled: dock.viewport.splitTool.available; hint: dock.editor.split_reason || "Cut the guide at any interior position"
        onClicked: dock.viewport.splitTool.start()
    }
    UiButton {
        visible: dock.editor.standalone && App.selection.selectedData.kind === "CURVE"
        text: "Branch"; glyph: "curve-branch"; enabled: dock.strip.editable
        onClicked: dock.strip.beginDrawing("BRANCH")
    }
    UiButton {
        visible: !!App.selection.selectedData.is_tissue && !App.selection.selectedData.readonly
        enabled: !App.runtime.state.waiting; text: "Preview inflation"
        onClicked: dock.strip.tissue.previewEditor.start()
    }
    UiButton {
        visible: dock.strip.splitComplete; text: "Undo split"
        onClicked: { dock.viewport.splitTool.receipt = ""; App.runtime.run("undo", {}) }
    }
    Label { visible: dock.strip.created && !dock.strip.splitComplete; text: "Curve created"; color: Theme.muted }
    Item { Layout.fillWidth: true }
}
