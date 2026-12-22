import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

WorkbenchEditor {
    id: studio
    objectName: "vcpStudioWindow"
    title: "VCP Studio  —  " + (mesh.name || "Imported mesh")
    visible: service.opened
    readonly property var service: App.meshFit.studio
    readonly property var s: service.state
    readonly property var mesh: App.meshFit.state
    readonly property var opts: s.options || ({})
    readonly property var steps: ["Mesh", "Placement", "Footprint", "Elevation", "Inflation", "Directions", "Customize", "Review"]
    readonly property var runs: ["", "", "footprint", "elevation", "inflation", "customize", "customize", "review"]
    readonly property bool busy: !!mesh.busy || !!s.busy
    property int page: 0
    onPageChanged: view.focusPage()
    property bool accepted: false
    property string tool: "Orbit"
    property bool unlocked: false
    property real radius: 20
    property int trace: -1
    property int pinned: -1
    property var overlay: [true,true,true]
    function field(group, key, value) {
        service.change(group, Object.assign({}, opts[group] || {}, {[key]:value}))
    }
    function go(index) {
        page = index
        tool = "Orbit"
        if (runs[index] && !busy) service.run(runs[index])
    }
    function leave() {
        accepted = true
        service.show(false)
    }
    onClosing: event => {
        if (!accepted && (busy || s.canUndo || s.step)) {
            event.accepted = false
            discard.open()
        } else leave()
    }
    Dialog {
        id: discard
        title: "Discard the Studio draft?"
        anchors.centerIn: parent
        modal: true
        standardButtons: Dialog.Discard | Dialog.Cancel
        onDiscarded: studio.leave()
        Label { text: "The imported mesh stays in the workbench."; color: Theme.text }
    }
    Shortcut { sequences: [StandardKey.Undo]; enabled: !studio.busy; onActivated: studio.service.move(-1) }
    Shortcut { sequences: [StandardKey.Redo]; enabled: !studio.busy; onActivated: studio.service.move(1) }
    Shortcut { sequence: "Escape"; enabled: !discard.visible; onActivated: {
        if (studio.pinned >= 0) studio.pinned = -1
        else if (studio.tool !== "Orbit") studio.tool = "Orbit"
        else studio.close()
    } }
    header: Rectangle {
        color: Theme.chrome
        implicitHeight: 50
        RowLayout {
            anchors.fill: parent
            anchors.margins: Theme.gap
            spacing: Theme.compactGap
            Repeater {
                model: studio.steps
                UiButton {
                    required property string modelData
                    required property int index
                    objectName: "studioStep" + index
                    Layout.fillWidth: true
                    text: modelData
                    checked: index === studio.page
                    flatStyle: !checked
                    enabled: !studio.busy && (!index || (!!studio.mesh.ready && !studio.mesh.source_pending &&
                             (index < 2 || !!studio.opts.original || !!studio.mesh.docked)))
                    onClicked: studio.go(index)
                }
            }
            Rectangle { Layout.preferredWidth: 1; Layout.preferredHeight: 22; color: Theme.border }
            UiButton { glyph: "undo"; hint: "Undo Studio edit"; enabled: !!studio.s.canUndo && !studio.busy; onClicked: studio.service.move(-1) }
            UiButton { glyph: "redo"; hint: "Redo Studio edit"; enabled: !!studio.s.canRedo && !studio.busy; onClicked: studio.service.move(1) }
        }
    }
    SplitView {
        anchors.fill: parent
        handle: Rectangle { implicitWidth: 4; color: SplitHandle.hovered ? Theme.accent : Theme.divider }
        StudioViewport {
            id: view
            editor: studio
            SplitView.fillWidth: true
            SplitView.minimumWidth: 480
        }
        Rectangle {
            color: Theme.panel
            SplitView.minimumWidth: 310
            SplitView.preferredWidth: 342
            SplitView.maximumWidth: 480
            ColumnLayout {
                anchors.fill: parent
                spacing: 0
                StudioInspector { editor: studio; Layout.fillWidth: true; Layout.fillHeight: true }
                Rectangle { Layout.fillWidth: true; height: 1; color: Theme.divider }
                ColumnLayout {
                    Layout.margins: Theme.inset
                    Layout.fillWidth: true
                    Label {
                        Layout.fillWidth: true
                        visible: !!text
                        color: Theme.danger
                        wrapMode: Text.Wrap
                        text: studio.s.message || studio.s.error || studio.mesh.error || ""
                    }
                    RowLayout {
                        UiButton { text: "Cancel"; onClicked: studio.close() }
                        Item { Layout.fillWidth: true }
                        UiButton { text: "Back"; enabled: studio.page > 0 && !studio.busy; onClicked: studio.go(studio.page-1) }
                        UiButton {
                            objectName: "studioNext"
                            primary: true
                            text: studio.busy ? "Stop" : studio.page === 7 ? (studio.s.valid ? "Create Tissue" : "Validate") : "Next  →"
                            enabled: studio.busy || (!!studio.mesh.ready && !studio.mesh.source_pending &&
                                     (!studio.page || studio.opts.original || studio.mesh.docked))
                            onClicked: {
                                if (studio.mesh.busy) App.meshFit.run("mesh_fit.cancel", {})
                                else if (studio.busy) studio.service.run("cancel")
                                else if (studio.page < 7) studio.go(studio.page+1)
                                else studio.service.run(studio.s.valid ? "create" : "review")
                            }
                        }
                    }
                }
            }
        }
    }
}
