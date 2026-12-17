import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    readonly property var tool: App.drawingTools
    readonly property var sheet: tool.state.membrane || ({})
    readonly property var review: sheet.review || ({})
    readonly property bool editing: tool.state.editing_membrane
    readonly property bool running: !!review.token && !review.ready && !review.error
    spacing: Theme.gap
    UiButton {
        objectName: "editMembrane"
        Layout.fillWidth: true
        visible: !panel.editing && !!panel.sheet.target
        text: "Edit Membrane"
        glyph: "curve-points"
        onClicked: panel.tool.membraneAction("Grab", {})
    }
    NumericSetting {
        visible: !!panel.sheet.target && !panel.review.token
        label: "Clearance (mm)"
        value: panel.sheet.clearance_mm || 0
        decimals: 2
        live: false
        onEdited: value => App.runtime.run("membrane.boundary", {target:panel.sheet.target, action:"clearance", clearance_mm:value})
    }
    UiCheck {
        visible: panel.editing && !panel.review.token
        text: "Show all boundary points"
        checked: panel.sheet.spacing_mm === 0
        onClicked: panel.tool.membraneAction("", {spacing_mm:checked ? 0 : 40})
    }
    ColumnLayout {
        Layout.fillWidth: true
        Layout.topMargin: Theme.gap
        spacing: Theme.gap
        Label {
            Layout.fillWidth: true
            text: "Direction"
            font.weight: Font.DemiBold
        }
        Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            color: panel.sheet.broken ? Theme.danger : Theme.muted
            visible: !panel.review.ready
            text: panel.sheet.broken ? "Repair the red segments to update linked Tissue."
                : panel.running ? "Generating directions…"
                : !panel.sheet.arrows?.length ? "Beta and Superellipse need a direction."
                : panel.sheet.arrows.map(a => a.provider + (a.reversed ? " (reversed)" : "")).join(", ")
        }
        UiButton {
            Layout.fillWidth: true
            text: "Draw arrow"
            glyph: "curve-draw"
            visible: !panel.editing && !panel.review.token
            onClicked: panel.tool.membraneAction("Arrow", {})
        }
        UiButton {
            Layout.fillWidth: true
            text: panel.running ? "Cancel generation" : panel.review.token ? "Discard proposal" : "Generate from MCS"
            hint: panel.review.token ? text : "Extract a mean curvature skeleton from this Membrane"
            onClicked: {
                if (panel.review.token) App.runtime.run("membrane.mcs.cancel", {})
                else {
                    panel.tool.membraneAction("Arrow", {})
                    App.runtime.run("membrane.mcs.preview", {target:panel.sheet.target})
                }
            }
        }
        MembraneReview { state: panel.review; visible: !!panel.review.ready }
    }
    Label {
        visible: !!text
        text: panel.sheet.error || panel.review.error || ""
        Layout.fillWidth: true
        color: Theme.danger
        wrapMode: Text.Wrap
    }
}
