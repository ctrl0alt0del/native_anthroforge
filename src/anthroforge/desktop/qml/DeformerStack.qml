import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    property string pieceId: ""
    property var item: ({})
    property string dropKey: ""
    function sameTarget(a, b) { return a.stage === b.stage && a.component === b.component }
    function dragTarget(y, source) {
        for (let i = 0; i < bindings.count; ++i) {
            const row = bindings.itemAt(i)
            if (!row || !sameTarget(row.binding.target, source.target)) continue
            const top = row.mapToItem(panel, 0, 0).y
            if (y >= top && y <= top + row.height) return row
        }
        return null
    }
    function moveTo(source, destination) {
        if (!destination || destination === source.id) return
        const group = item.deformers.filter(b => sameTarget(b.target, source.target)).map(b => b.id)
        const from = group.indexOf(source.id), to = group.indexOf(destination)
        if (from < 0 || to < 0) return
        group.splice(to, 0, group.splice(from, 1)[0])
        App.authoring.edit("deformer.order", {target: source.target, bindings: group})
    }
    Layout.fillWidth: true; spacing: Theme.inset
    property var opened: null
    readonly property var entries: item.deformers || []
    readonly property string owner: item.id || ""
    readonly property string activeBinding: opened === null && entries.length === 1 ? entries[0].id : entries.some(row => row.id === opened) ? opened : ""
    onOwnerChanged: opened = null
    RowLayout {
        Layout.fillWidth: true
        Label { text: panel.entries.length === 1 ? "1 modifier" : panel.entries.length + " modifiers"; color: Theme.muted; Layout.fillWidth: true }
        UiButton {
            objectName: "addModifier"; text: "Add modifier…"; onClicked: add.open()
            UiMenu {
                id: add; y: parent.height
                UiMenuItem { text: "Lattice on base piece"; visible: !!panel.pieceId; onTriggered: App.authoring.addBaseLattice(panel.pieceId) }
                UiMenuItem { text: "Geometry lattice"; visible: !panel.item.is_control; onTriggered: App.authoring.addDeformer("LATTICE") }
                UiMenuItem { text: "Hook"; onTriggered: App.authoring.addDeformer("HOOK") }
                UiMenuItem { text: "Shrinkwrap…"; visible: !panel.item.is_control; onTriggered: surfacePopup.open() }
                UiMenuItem { text: "Subdivision"; visible: !panel.item.is_control; onTriggered: App.authoring.edit("modifier.add",{entity:panel.item.id,kind:"SUBDIVISION"}) }
                UiMenuItem { text: "Displacement"; visible: !panel.item.is_control; onTriggered: App.authoring.edit("modifier.add",{entity:panel.item.id,kind:"DISPLACE"}) }
            }
            Popup {
                id: surfacePopup; x: parent.width - width; y: parent.height; margins: Theme.gap
                padding: Theme.inset; width: Math.min(320,panel.width); focus: true
                background: Rectangle { color: Theme.panel; border.color: Theme.border; radius: Theme.radius }
                contentItem: SurfaceSelector {
                    onActivated: surface => {
                        App.authoring.edit("shrinkwrap.add",{target:{owner:panel.owner},surface:{target:surface.id,role:surface.role}})
                        surfacePopup.close()
                    }
                }
            }
        }
        UiHelp { explanation: panel.item.stable_geometry_members === false ? "Edit cage points for local deformation of a segment chain." : "Select points while editing to bind a Hook to them. Drag the grip to reorder modifiers on the same target." }
    }
    Repeater {
        id: bindings; model: panel.entries
        ModifierCard { required property var modelData; binding: modelData; stack: panel }
    }
}
