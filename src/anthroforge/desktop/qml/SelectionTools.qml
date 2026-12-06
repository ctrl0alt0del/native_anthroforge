import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: context
    required property var strip
    readonly property var selected: App.selection.selectedData
    readonly property var editor: strip.editor
    readonly property var viewport: strip.viewport
    readonly property bool body: editor.primitive?.kind === "BODY"
    readonly property bool curve: selected.kind === "CURVE"
    readonly property var guide: editor.curves?.[0] || ({})
    readonly property bool geodesic: guide.engine === "GEODESIC"
    readonly property bool writable: !!selected.id && !selected.readonly && !App.runtime.state.waiting
    readonly property string anchor: selected.attachment?.child_mode || "FACE_CENTER"
    readonly property var fields: strip.tissue.item.fields || []
    spacing: Theme.gap

    Label {
        text: context.selected.name || "Select an object to see its tools"
        color: context.selected.id ? Theme.text : Theme.muted; font.pixelSize: 15; font.weight: Font.DemiBold
        Layout.maximumWidth: 230; elide: Text.ElideRight; Layout.rightMargin: 8
    }
    UiButton {
        objectName: "editPrimitive"; visible: context.strip.hasTools
        text: context.editor.standalone ? "Edit curve" : context.editor.kind === "LATTICE" ? "Edit cage points" :
              context.editor.curves?.length ? "Edit guide" : "Edit vertices"
        glyph: context.editor.kind === "LATTICE" ? "grid" : "curve-points"
        onClicked: context.strip.editSelection()
    }
    SplitAction { knife: context.viewport.splitTool; visible: context.body || context.curve; enabled: context.writable }
    UiButton {
        objectName: "branchSelection"; visible: context.curve; text: "Branch"; glyph: "curve-branch"
        enabled: context.writable; onClicked: context.strip.beginDrawing("BRANCH")
    }
    BodyFromGuide { selected: context.selected; enabled: context.writable }
    UiButton {
        visible: context.curve && (context.geodesic || !context.guide.bindings)
        text: context.geodesic ? "Create fiber" : "Attach curve…"; glyph: "fiber-add"; enabled: context.writable
        onClicked: context.geodesic ? App.construction.createConstruction("fiber.create", {curve: context.selected.id}) : attachment.open()
        Popup {
            id: attachment; width: 320; height: Math.min(context.viewport.height, fiberForm.implicitHeight + 2 * padding)
            y: -height - Theme.gap; padding: Theme.inset
            background: Rectangle { color: Theme.panel; border.color: Theme.border; radius: Theme.radius }
            contentItem: UiScrollView {
                id: formScroll; contentWidth: availableWidth
                FiberCreation { id: fiberForm; width: formScroll.availableWidth; curve: context.guide; onSubmitted: attachment.close() }
            }
            Connections { target: App.selection; function onSelectionChanged() { attachment.close() } }
        }
    }
    UiButton {
        visible: !!context.selected.parent && !!context.selected.attachment && context.anchor !== "OBJECT_ORIGIN"
        enabled: context.writable; text: "Pick anchor"; glyph: "target"
        onClicked: { context.viewport.anchorMode = context.anchor; context.viewport.forceActiveFocus() }
    }
    UiButton {
        visible: !!context.selected.is_tissue; enabled: context.writable
        objectName: "tissuePreviewStart"; text: "Preview inflation"; onClicked: context.strip.tissue.previewEditor.start()
    }
    UiButton {
        objectName: "editTissueSource"; visible: !!context.selected.is_tissue && !!context.strip.tissue.item.source
        text: "Edit source"; glyph: "curve-points"; enabled: context.writable
        onClicked: App.construction.editConstruction(context.strip.tissue.item.source)
    }
    UiButton {
        visible: !!context.selected.is_tissue && context.fields.length > 0; text: "Edit weights…"; enabled: context.writable
        onClicked: editFields.open()
        UiMenu {
            id: editFields; y: -height - Theme.gap
            Repeater {
                model: context.fields
                UiMenuItem {
                    required property var modelData
                    text: modelData.name
                    onTriggered: { context.strip.tissue.fieldEditor.focused = modelData.name; App.authoring.editTissueField(modelData.name) }
                }
            }
        }
    }
    UiButton {
        visible: !!context.selected.is_tissue && context.fields.length > 0; text: "Paint weights…"; enabled: context.writable
        onClicked: fieldMenu.open()
        UiMenu {
            id: fieldMenu; y: -height - Theme.gap
            Repeater {
                model: context.fields
                UiMenuItem {
                    required property var modelData
                    text: modelData.name; onTriggered: App.tissuePainting.begin(modelData.name)
                }
            }
        }
    }
    UiButton {
        visible: context.selected.kind === "IMAGE"; objectName: "traceImage"; text: "Trace image"; glyph: "curve-draw"
        enabled: context.writable; onClicked: App.drawingTools.traceImage(context.selected.id)
    }
    UiButton {
        visible: context.selected.kind === "IMAGE"; objectName: "calibrateImage"; text: "Calibrate distance…"
        enabled: context.writable && !App.runtime.state.editing; onClicked: App.imageTools.start()
    }
    Repeater {
        model: context.editor.kind === "HOOK" || context.strip.splitComplete ? (context.editor.bindings || []).slice(0, 2) : []
        UiButton {
            required property var modelData
            text: modelData.name; glyph: "target"; hint: "Select connected object"
            onClicked: App.selection.select(modelData.owner)
        }
    }
    UiButton {
        visible: context.strip.splitComplete; text: "Undo split"
        onClicked: { context.viewport.splitTool.receipt = ""; App.runtime.run("undo", {}) }
    }
    Label { visible: context.strip.created && !context.strip.splitComplete; text: "Curve created"; color: Theme.muted }
    Item { Layout.fillWidth: true }
}
