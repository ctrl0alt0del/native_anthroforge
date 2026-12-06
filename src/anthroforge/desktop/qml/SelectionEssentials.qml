import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: summary
    required property var selected
    required property var body
    required property var tissue
    readonly property var editor: App.authoring.state
    readonly property var guides: editor.curves || []
    readonly property var links: selected.is_control ? editor.bindings || [] : selected.users || []
    readonly property bool writable: !selected.readonly && !App.runtime.state.waiting
    signal detailsRequested()
    Layout.fillWidth: true; spacing: Theme.inset

    Label {
        text: summary.body.piece.id ? "Dimensions" : summary.selected.is_tissue ? "Inflation" :
              summary.selected.is_control ? "Connected objects" : summary.editor.standalone ? "Curve" : "Selection"
        color: Theme.text; font.pixelSize: 15; font.weight: Font.DemiBold
    }
    BodyDimensions {
        visible: !!summary.body.piece.id; enabled: summary.writable
        editorPanel: summary.body
    }
    UiCombo {
        visible: summary.guides.length > 1; Layout.fillWidth: true
        Accessible.name: "Guide to inspect"; model: summary.guides; textRole: "name"
        currentIndex: summary.body.guideIndex
        onActivated: index => summary.body.guideIndex = index
    }
    UiButton {
        visible: !!summary.body.curve.id && !summary.editor.standalone
        Layout.fillWidth: true; alignLeft: true; glyph: "curve-points"
        text: "Guide · " + (summary.body.curve.name || "Select guide")
        hint: "Select the guide curve"; onClicked: App.selection.select(summary.body.curve.id)
    }
    Label {
        visible: !!text; Layout.fillWidth: true; wrapMode: Text.WordWrap; color: Theme.muted
        text: summary.editor.standalone ? DisplayNames.label(summary.body.curve.engine || "") + " · " +
              (summary.body.curve.points || []).length + " control points" : summary.description()
    }
    BodyFromGuide { selected: summary.selected; enabled: summary.writable }
    UiButton {
        visible: summary.selected.kind === "CURVE"; text: "Create fiber"; glyph: "fiber-add"
        enabled: summary.writable; Layout.fillWidth: true
        hint: summary.body.curve.engine === "GEODESIC" ? "Create a fiber from this surface guide" : "Attach curve endpoints to nearby anatomy to create a fiber"
        onClicked: {
            const action = summary.body.curve.engine === "GEODESIC" ? "fiber.create" : "construction.curve.attach"
            App.construction.createConstruction(action, {curve: summary.selected.id})
        }
    }
    NumericSetting {
        visible: !!summary.selected.is_tissue && !!summary.tissue.part.id; enabled: summary.writable
        propertyReference: ({target:summary.selected.id,path:["parts","@"+summary.tissue.part.id,summary.tissue.side,"inflation","amount"]})
        length: true; label: summary.tissue.muscleMode ? "Depth" : "Amount"
        value: summary.tissue.inflation.amount || 0; onEdited: value => summary.tissue.inflate("amount", value)
    }
    Label { visible: !summary.selected.is_control && summary.links.length > 0; text: "Used by"; color: Theme.text; font.weight: Font.DemiBold }
    Repeater {
        model: summary.links.slice(0, 3)
        UiButton {
            required property var modelData
            Layout.fillWidth: true; alignLeft: true; glyph: "target"
            text: modelData.name; onClicked: App.selection.select(modelData.owner || modelData.id)
        }
    }
    Label { visible: summary.links.length > 3; text: (summary.links.length - 3) + " more in All properties"; color: Theme.muted }
    Rectangle { Layout.fillWidth: true; Layout.topMargin: 6; implicitHeight: 1; color: Theme.divider }
    UiButton {
        objectName: "allProperties"; text: "All properties"; glyph: "more"; alignLeft: true
        Layout.fillWidth: true; onClicked: summary.detailsRequested()
    }
    function description() {
        if (selected.is_tissue) return DisplayNames.label(tissue.inflation.mode || "") + (tissue.item.both_sides ? " · Side " + tissue.side.toUpperCase() : "")
        if (selected.is_control) return links.length ? "" : "No objects bound."
        if (body.curve.id) return ""
        if (selected.kind === "IMAGE") return "Reference image"
        if (selected.is_construction) return selected.parent ? "Attached to " + (App.selection.objectRecord(selected.parent).name || "parent") : "In world space"
        return selected.primitive ? DisplayNames.label(selected.primitive.kind) : "Group of anatomical objects"
    }
}
