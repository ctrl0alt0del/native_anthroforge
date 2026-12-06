import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property var item
    readonly property bool anchor: item.kind === "ANCHOR"
    Layout.fillWidth: true; spacing: Theme.gap
    UiSection {
        title: panel.anchor ? "Anchor" : "Point"
        MirrorSharing { visible: !!panel.item.binding; source: panel.item.id || ""; binding: "binding" }
        VectorSetting { visible: !panel.anchor; label: "Local position"; length: true; values: panel.item.point_position || [0,0,0]; onEdited: values=>App.runtime.run("construction.point.update",{target:panel.item.id,position:values}) }
        UiDetail { label: "World position"; value: (panel.item.world_position || []).map(v=>v.toFixed(4)).join(", ")+" m" }
        UiDetail { visible: panel.anchor; label: "Binding"; value: "Retained surface location" }
    }
    UiButton {
        text: "Create Anchor"; visible: !panel.anchor && !!panel.item.guide
        onClicked: App.construction.createConstruction("anchor.create", {source:panel.item.id})
    }
    UiButton {
        text: "Rebind Anchor"; visible: panel.anchor
        onClicked: App.runtime.run("anchor.rebind", {target:panel.item.id})
    }
    UiSection {
        visible: !panel.anchor
        title: "Anatomical attachment"; expanded: false
        SurfaceSelector { id: surface; objectName: "pointAttachmentSurface" }
        UiButton {
            text: panel.item.binding ? "Rebind Point at cursor" : "Attach Point"
            enabled: !!surface.current.ready
            onClicked: {
                const args = {parent:surface.current.id,role:surface.current.role}
                if (panel.item.binding) {
                    args.target = panel.item.id
                    args.position = App.runtime.state.cursor
                    App.runtime.run("construction.point.rebind",args)
                } else {
                    args.source = panel.item.id
                    App.runtime.run("construction.point.attach",args)
                }
            }
        }
    }
}
