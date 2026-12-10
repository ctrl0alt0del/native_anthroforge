import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs

// The SCP graph editor (specification §2, §9): a non-modal top-level window in the same
// application. Stages run Preparation → Graph → Shape; the stage pane sits left of one viewport.
ApplicationWindow {
    id: editor
    readonly property var service: App.graphEditor
    readonly property var editorState: service.state
    readonly property bool idle: !editorState.busy
    property var afterLeave: null
    title: "SCP graph editor" + (editorState.editing ? " — " + editorState.editing + " (document)" : editorState.fileName ? " — " + editorState.fileName : editorState.active ? " — Unsaved bone" : "") + (editorState.dirty ? " *" : "")
    width: 1280; height: 820; minimumWidth: 960; minimumHeight: 620
    visible: service.opened
    // An independent top-level window: it neither stays above the main window nor inherits its
    // window shortcuts (Ctrl+Z here undoes the editor's own history).
    transientParent: null
    color: Theme.background
    font.family: "Segoe UI"; font.pixelSize: 12
    palette.window: Theme.panel; palette.windowText: Theme.text; palette.text: Theme.text
    palette.buttonText: Theme.text; palette.button: Theme.header; palette.base: Theme.field
    palette.highlight: Theme.selection; palette.highlightedText: Theme.text
    palette.toolTipBase: Theme.header; palette.toolTipText: Theme.text; palette.placeholderText: Theme.muted
    palette.disabled.windowText: Theme.muted; palette.disabled.buttonText: Theme.muted

    function leave(next) {
        if (editorState.dirty) { afterLeave = next; unsavedDialog.open(); }
        else next();
    }
    function save(next) {
        if (editorState.fileName) { if (service.save() && next) next(); }
        else { afterLeave = next; saveDialog.open(); }
    }
    // Unsaved work asks first, then closes again. The close itself is accepted, never replaced by
    // hiding: Qt quits only after an accepted close of its last window.
    function closeEditor() { editor.close(); }
    onClosing: close => {
        viewport.cancelDrag();
        if (editorState.dirty) { close.accepted = false; leave(closeEditor); return; }
        service.closeFile();
        service.setOpen(false);
    }

    Action { id: newAction; text: "New from mesh…"; enabled: editor.idle; onTriggered: editor.leave(() => meshDialog.open()) }
    Action { id: openAction; text: "Open…"; enabled: editor.idle; onTriggered: editor.leave(() => openDialog.open()) }
    Action { id: saveAction; text: "Save"; enabled: editor.idle && editorState.active; onTriggered: editor.save(null) }
    Action { id: saveAsAction; text: "Save as…"; enabled: editor.idle && editorState.active; onTriggered: { editor.afterLeave = null; saveDialog.open(); } }
    Action { id: addAction; text: "Add to document"; enabled: editor.idle && !!editorState.canAdd; onTriggered: editor.service.addToDocument() }
    Action { id: applyAction; text: "Apply to " + (editorState.editing || "document"); enabled: editor.idle && !!editorState.canApply && !viewport.dragging; onTriggered: editor.service.applyToDocument() }
    Connections { target: editor.service; function onNewRequested() { newAction.trigger(); } }
    Action { id: undoAction; text: "Undo"; enabled: editor.idle && !!editorState.canUndo && !viewport.dragging; onTriggered: editor.service.undo() }
    Action { id: redoAction; text: "Redo"; enabled: editor.idle && !!editorState.canRedo && !viewport.dragging; onTriggered: editor.service.redo() }

    menuBar: Rectangle {
        implicitHeight: 44; color: Theme.chrome
        Rectangle { width: parent.width; height: 1; anchors.bottom: parent.bottom; color: Theme.divider }
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: Theme.inset; anchors.rightMargin: Theme.inset; spacing: Theme.gap
            UiMenuBar {
                UiMenu {
                    title: "File"
                    UiMenuItem { action: newAction; shortcutHint: "Ctrl+N" }
                    UiMenuItem { action: openAction; shortcutHint: "Ctrl+O" }
                    MenuSeparator {}
                    UiMenuItem { action: saveAction; shortcutHint: "Ctrl+S" }
                    UiMenuItem { action: saveAsAction; shortcutHint: "Ctrl+Shift+S" }
                    MenuSeparator {}
                    UiMenuItem { action: addAction }
                    UiMenuItem { action: applyAction; visible: !!editorState.editing }
                    MenuSeparator {}
                    UiMenuItem { text: "Close window"; onTriggered: editor.close() }
                }
                UiMenu {
                    title: "Edit"
                    UiMenuItem { action: undoAction; shortcutHint: "Ctrl+Z" }
                    UiMenuItem { action: redoAction; shortcutHint: "Ctrl+Shift+Z" }
                }
                UiMenu {
                    title: "View"
                    UiMenuItem { text: "Frame bone"; shortcutHint: "F"; onTriggered: viewport.frame() }
                    UiMenuItem { text: "X-ray"; checkable: true; checked: viewport.xray; onTriggered: viewport.xray = checked }
                    UiMenuItem { text: "Graph"; checkable: true; checked: viewport.showGraph; onTriggered: viewport.showGraph = checked }
                }
            }
            Rectangle { Layout.preferredWidth: 1; Layout.preferredHeight: 20; color: Theme.divider }
            GraphEditorStages { stages: editorState.stages || ({}); stage: editorState.stage || "Preparation"; enabled: editor.idle && !viewport.dragging; onChosen: name => editor.service.setStage(name) }
            Item { Layout.fillWidth: true }
            UiButton { objectName: "applyBone"; text: applyAction.text; visible: !!editorState.editing; enabled: applyAction.enabled; hint: "Write this bone back to the document as one undoable change"; onClicked: applyAction.trigger() }
            UiButton { glyph: "undo"; text: "Undo"; display: AbstractButton.IconOnly; hint: "Undo (Ctrl+Z)"; flatStyle: true; enabled: undoAction.enabled; onClicked: undoAction.trigger() }
            UiButton { glyph: "redo"; text: "Redo"; display: AbstractButton.IconOnly; hint: "Redo (Ctrl+Shift+Z)"; flatStyle: true; enabled: redoAction.enabled; onClicked: redoAction.trigger() }
        }
    }

    Item {
        // Shortcuts live in the window's content so they belong to this window, not the main one.
        Repeater {
            model: [["Ctrl+N", newAction], ["Ctrl+O", openAction], ["Ctrl+S", saveAction], ["Ctrl+Shift+S", saveAsAction],
                    ["Ctrl+Z", undoAction], ["Ctrl+Shift+Z", redoAction], ["Ctrl+Y", redoAction]]
            Item {
                required property var modelData
                Shortcut { sequence: modelData[0]; enabled: modelData[1].enabled; onActivated: modelData[1].trigger() }
            }
        }
        // Viewport keys work wherever focus is; a focused text field still takes typed letters.
        Repeater {
            model: ["W", "E", "R", "F", "Delete"]
            Item {
                required property string modelData
                Shortcut { sequence: modelData; enabled: editor.idle && editorState.active; onActivated: viewport.key(modelData) }
            }
        }
    }
    SplitView {
        anchors.fill: parent
        handle: Rectangle {
            objectName: "graphEditorSplitter"; implicitWidth: 6
            color: SplitHandle.hovered || SplitHandle.pressed ? Theme.accent : Theme.background
        }
        Rectangle {
            objectName: "graphEditorInspector"
            SplitView.preferredWidth: 330; SplitView.minimumWidth: 202
            SplitView.maximumWidth: Math.min(480, editor.width * .45)
            color: Theme.panel
            ColumnLayout {
                anchors.fill: parent; anchors.margins: Theme.inset; spacing: Theme.gap
                visible: editorState.active
                UiScrollView {
                    id: paneScroll; Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                    contentWidth: availableWidth
                    Loader {
                        width: paneScroll.availableWidth
                        id: stageLoader
                        sourceComponent: !editorState.active ? null : viewport.stage === "Shape" ? shapePane
                                         : viewport.stage === "Graph" ? graphPane : preparationPane
                        Component { id: shapePane; GraphEditorShape { toolMode: viewport.toolMode } }
                        Component { id: graphPane; GraphEditorGraph {} }
                        Component { id: preparationPane; GraphEditorPreparation {} }
                        Connections {
                            target: viewport
                            function onTransformRequested() {
                                if (viewport.stage === "Shape" && stageLoader.item) stageLoader.item.showControl()
                            }
                        }
                    }
                }
                UiButton {
                    objectName: "graphEditorExtract"
                    visible: viewport.stage === "Preparation"
                    Layout.fillWidth: true; primary: true
                    text: editorState.stages?.Graph ? "Extract again" : "Extract graph"
                    enabled: editor.idle && !!editorState.preparation?.ready
                    hint: editorState.stages?.Graph ? "Replace the existing graph from the working mesh" : "Build a graph from the prepared mesh"
                    onClicked: editor.service.request("extract", {})
                }
            }
            ColumnLayout {
                anchors.fill: parent; anchors.margins: Theme.inset; spacing: Theme.gap
                visible: !editorState.active
                Label { text: "Start"; font.pixelSize: 15; font.weight: Font.DemiBold; color: Theme.text }
                UiButton { text: "New from mesh…"; primary: true; Layout.fillWidth: true; enabled: editor.idle; onClicked: newAction.trigger() }
                UiButton { text: "Open graph SCP…"; Layout.fillWidth: true; enabled: editor.idle; onClicked: openAction.trigger() }
                Item { Layout.fillHeight: true }
            }
            Rectangle { anchors.right: parent.right; width: 1; height: parent.height; color: Theme.divider }
        }
        ColumnLayout {
            SplitView.fillWidth: true; spacing: 0
            GraphEditorViewport { id: viewport; Layout.fillWidth: true; Layout.fillHeight: true; focus: true }
            GraphEditorToolbar { Layout.fillWidth: true; viewport: viewport; visible: !!editorState.active }
        }
    }

    footer: Rectangle {
        implicitHeight: 30; color: Theme.chrome
        Rectangle { width: parent.width; height: 1; color: Theme.divider }
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: Theme.inset; anchors.rightMargin: Theme.inset; spacing: Theme.gap
            BusyIndicator { visible: !editor.idle; running: visible; Layout.preferredWidth: 18; Layout.preferredHeight: 18 }
            Label {
                Layout.fillWidth: true; elide: Text.ElideRight
                text: !editor.idle ? editor.busyText(editorState.busyLabel) + "…" : editorState.error || editorState.notice || editor.statusText()
                color: editorState.error && editor.idle ? Theme.danger : Theme.muted
            }
        }
    }
    function busyText(label) {
        return ({"New from mesh": "Importing and preparing the bone", "Open": "Opening the graph SCP", "extract": "Extracting the graph (MCS)",
                 "target": "Preparing the working mesh", "identity": "Preparing the bone", "fitMirror": "Fitting the mirror plane",
                 "mirrorHalf": "Building mirror half", "graphMirroring": "Building the mirrored graph", "surface": "Rebuilding the surface"})[label] || "Working";
    }
    function statusText() {
        if (!editorState.active) return "No bone open";
        const p = editorState.preparation || {}, g = editorState.graph || {};
        const parts = [p.faces ? p.faces.toLocaleString(Qt.locale(), "f", 0) + " working faces" : "Not prepared"];
        if (g.available) parts.push(g.branches + " branches", g.controls + " controls" + (g.mirrored ? ", mirrored" : ""));
        return parts.join(" · ");
    }

    ReplacementReview { id: graphReview; objectName: "graphReplacementReview"; service: App.graphReplacement }
    FileDialog { id: meshDialog; title: "New graph SCP from mesh"; nameFilters: ["Mesh files (*.obj *.stl *.ply)"]; onAccepted: { importOptions.file = selectedFile.toString(); importUnits.currentIndex = 0; importOptions.open(); } }
    FileDialog { id: openDialog; title: "Open graph SCP"; nameFilters: ["Graph SCP (*.afgraph)"]; onAccepted: editor.service.openFile(selectedFile.toString()) }
    FileDialog {
        id: saveDialog; title: "Save graph SCP"; fileMode: FileDialog.SaveFile; defaultSuffix: "afgraph"; nameFilters: ["Graph SCP (*.afgraph)"]
        onAccepted: { if (editor.service.saveAs(selectedFile.toString()) && editor.afterLeave) { const next = editor.afterLeave; editor.afterLeave = null; next(); } }
        onRejected: editor.afterLeave = null
    }
    UiDialog {
        id: importOptions; title: "New from mesh"; modal: true; anchors.centerIn: parent; width: 420
        property string file: ""
        ColumnLayout {
            anchors.fill: parent; spacing: Theme.gap
            Label { text: importOptions.file; Layout.fillWidth: true; elide: Text.ElideMiddle; color: Theme.muted }
            Label { text: "Source units (required)"; color: Theme.text }
            UiCombo { id: importUnits; Layout.fillWidth: true; model: ["Choose source units…", "Metres", "Centimetres", "Millimetres"] }
            UiCheck { id: importYUp; text: "Convert Y-up source to Z-up" }
            Label { text: "One bone per file. Named objects or groups identify it; otherwise the largest connected piece."; Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted; font.pixelSize: 11 }
            RowLayout {
                Layout.topMargin: Theme.gap; spacing: Theme.gap
                Item { Layout.fillWidth: true }
                UiButton { text: "Cancel"; onClicked: importOptions.close() }
                UiButton {
                    text: "Prepare bone"; primary: true; enabled: importUnits.currentIndex > 0
                    onClicked: { editor.service.newFromMesh(importOptions.file, [0, 1, .01, .001][importUnits.currentIndex], importYUp.checked); importOptions.close(); }
                }
            }
        }
    }
    UiDialog {
        id: unsavedDialog; title: "Save changes to this bone?"; modal: true; anchors.centerIn: parent; width: 420; closePolicy: Popup.CloseOnEscape
        Label { width: parent.width; wrapMode: Text.Wrap; color: Theme.muted; text: "Your changes to " + (editorState.fileName || "the unsaved bone") + " are lost if you don't save them." }
        footer: GraphEditorDialogButtons {
            UiButton { text: "Cancel"; onClicked: { editor.afterLeave = null; unsavedDialog.close(); } }
            UiButton { text: "Discard"; onClicked: { unsavedDialog.close(); const next = editor.afterLeave; editor.afterLeave = null; editor.service.closeFile(); if (next) next(); } }
            UiButton { text: "Save"; primary: true; onClicked: { unsavedDialog.close(); const next = editor.afterLeave; editor.afterLeave = null; editor.save(next); } }
        }
    }
    UiDialog {
        id: resetDialog; title: "Reset later work?"; modal: true; anchors.centerIn: parent; width: 420; closePolicy: Popup.NoAutoClose
        visible: !!editorState.pending
        Label { width: parent.width; wrapMode: Text.Wrap; color: Theme.muted; text: editor.resetText(editorState.pending?.resets || []) }
        footer: GraphEditorDialogButtons {
            UiButton { text: "Cancel"; onClicked: editor.service.cancelPending() }
            UiButton { text: "Reset and apply"; primary: true; onClicked: editor.service.confirm() }
        }
    }
    function resetText(resets) {
        const names = resets.map(name => ({"graph": "the graph and its shape", "shape edits": "the shape edits", "FK root": "the chosen FK root", "slid handles": "the slid handles"})[name] || name);
        const list = names.length > 1 ? names.slice(0, -1).join(", ") + " and " + names[names.length - 1] : names[0] || "";
        return "This change resets " + list + " to their defaults. Undo brings them back.";
    }
}
