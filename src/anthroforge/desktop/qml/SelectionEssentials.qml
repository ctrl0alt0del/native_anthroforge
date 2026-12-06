import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: summary
    required property var selected
    required property var body
    property bool editingTissueShape: false
    required property var tissue
    readonly property var editor: App.authoring.state
    readonly property var guides: editor.curves || []
    readonly property var links: selected.is_control ? editor.bindings || [] : selected.users || []
    readonly property bool writable: !selected.readonly && !App.runtime.state.waiting
    Layout.fillWidth: true; spacing: Theme.inset

    Label {
        visible: !!summary.body.piece.id || (!!summary.selected.is_tissue && !summary.editingTissueShape)
        text: summary.body.piece.id ? "Dimensions" : "Inflation"
        color: Theme.text; font.pixelSize: 15; font.weight: Font.DemiBold
    }
    BodyDimensions {
        visible: !!summary.body.piece.id; enabled: summary.writable
        editorPanel: summary.body
    }
    UiCombo {
        visible: summary.guides.length > 1; Layout.fillWidth: true
        objectName: "curveChoice"; Accessible.name: "Guide to inspect"; model: summary.guides; textRole: "name"
        currentIndex: summary.body.guideIndex
        onActivated: index => summary.body.guideIndex = index
    }
    Label {
        visible: !!text; Layout.fillWidth: true; wrapMode: Text.WordWrap; color: Theme.muted
        text: summary.editor.standalone || summary.editingTissueShape ? "" : summary.description()
    }
    NumericSetting {
        objectName: "tissueInflationAmount"
        visible: !!summary.selected.is_tissue && !!summary.tissue.part.id; enabled: summary.writable
        propertyReference: ({target:summary.selected.id,path:["parts","@"+summary.tissue.part.id,summary.tissue.side,"inflation","amount"]})
        length: true; label: summary.tissue.muscleMode ? "Depth" : "Amount"
        value: summary.tissue.inflation.amount || 0; onEdited: value => summary.tissue.inflate("amount", value)
    }
    SelectionConnections {
        selected: summary.selected; links: summary.links
        guide: summary.editor.standalone ? ({}) : summary.body.curve
    }
    function description() {
        if (selected.is_tissue) return DisplayNames.label(tissue.inflation.mode || "") + (tissue.item.both_sides ? " · Side " + tissue.side.toUpperCase() : "")
        if (selected.is_control) return links.length ? "" : "No objects bound."
        if (body.curve.id) return ""
        if (selected.kind === "IMAGE") return ""
        if (selected.is_construction) return selected.parent ? "Attached to " + (App.selection.objectRecord(selected.parent).name || "parent") : "In world space"
        return selected.primitive ? "" : "Group of anatomical objects"
    }
}
