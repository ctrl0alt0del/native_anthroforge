import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Dialogs

ApplicationWindow {
    id: window
    width: 1440; height: 900; minimumWidth: 1050; minimumHeight: 680
    visible: true
    title: "AnthroForge — " + App.project.documentName + (App.runtime.state.dirty ? " *" : "")
    color: Theme.background
    font.family: "Segoe UI"; font.pixelSize: 12
    palette.window: Theme.panel; palette.windowText: Theme.text; palette.text: Theme.text
    palette.buttonText: Theme.text; palette.button: Theme.header; palette.base: Theme.field
    palette.highlight: Theme.selection; palette.highlightedText: Theme.text
    palette.light: Theme.hover; palette.midlight: Theme.selection; palette.mid: Theme.hover
    palette.dark: Theme.border; palette.alternateBase: Theme.header; palette.toolTipBase: Theme.header
    palette.toolTipText: Theme.text; palette.placeholderText: Theme.muted
    palette.disabled.windowText: Theme.muted; palette.disabled.buttonText: Theme.muted
    property string chosenImport: ""
    readonly property bool chosenGraph: chosenImport.toLowerCase().endsWith(".afgraph")  // Records its own units and up axis.
    readonly property bool replacingGraph: App.authoring.state.primitive?.kind === "GRAPH"  // Its source is an .afgraph file.
    property string blockedSavePath: ""
    property string replacementPath: ""
    property bool closingConfirmed: false
    property bool activityOpen: false
    property bool issuesOpen: false
    property string stage: "SCP"
    property string skeletonPage: "Shape"
    property string tissuePage: ""
    readonly property string stagePage: stage === "Skin" ? "Skin" : stage === "VCP" ? tissuePage : skeletonPage
    readonly property string taskPage: stagePage === "Shape" ? "" : stagePage
    property bool navigationDismissed: false
    property bool browsingObjects: false
    property bool evidenceOpen: false
    property var evidenceOrigin: null
    function openEvidence(report) {
        evidenceOrigin = activeFocusItem
        evidence.report = report
        evidenceOpen = true
        if (report === "Selection") App.workbench.setPage(inspectorHeader.category, "Inspect")
    }
    function closeEvidence() {
        evidenceOpen = false
        if (evidence.report === "Selection") App.workbench.setPage(inspectorHeader.category, "Shape")
        if (evidenceOrigin && evidenceOrigin.visible) evidenceOrigin.forceActiveFocus()
        else if (App.selection.selectedId) inspectorHeader.focusInspect()
        else viewport.forceActiveFocus()
    }
    readonly property bool showingTask: !!taskPage && !browsingObjects
    readonly property int drawerHeight: Math.min(290, Math.round(panels.height * 0.32))
    onActivityOpenChanged: if (activityOpen) { issuesOpen = false; evidenceOpen = false }
    onIssuesOpenChanged: if (issuesOpen) { activityOpen = false; evidenceOpen = false }
    onEvidenceOpenChanged: if (evidenceOpen) { activityOpen = false; issuesOpen = false }
    Connections { target: App.shortcutPanel; function onRevealRequested() { window.showInspector("Shortcuts") } }
    Connections { target: App.tissueInspection; function onFindingsRequested() { window.issuesOpen=true; window.activityOpen=false; } }
    Connections { target: App.spatialEvidence; function onFindingsRequested() { window.issuesOpen=true; window.activityOpen=false; } }
    property string activeTool: "Move"
    readonly property var keyboardManager: keyboard
    readonly property bool typing: keyboard.typing
    readonly property bool modalOpen: skeletonFile.visible || skeletonUpdateDialog.visible || assemblyFile.visible || assemblyDialog.visible || recoveryDialog.visible || tissueSourcePicker.visible || tissueRetargetReview.visible || meshReplacementReview.visible || replacementFile.visible || pinRepairDialog.visible || preferencesDialog.visible || surfaceGrouping.visible || reportsDialog.visible || feedbackDialog.visible || imageFile.visible || reportDialog.visible || importOptions.visible || saveChoice.visible || waitingDialog.visible || discardDialog.visible || closeDialog.visible || helpDialog.visible || messageDialog.visible || inspector.dialogVisible || deleteDialog.visible || importFile.visible || openDialog.visible || saveDialog.visible
    readonly property int activeJobCount: App.activityModel.activeCount
    readonly property bool jobFailed: App.activityModel.hasFailures
    readonly property bool guideToolActive: App.drawingTools.state.guide_active || false
    function inspectScene(): string { return viewport.inspectScene(); }
    function switchStage(next) {
        navigationDismissed = false
        if (stage === next) { browsingObjects = App.workbench.focusEditor && !taskPage; return }
        if (next === "VCP" && !tissuePage) tissuePage = App.selection.treeRows.some(row => row.is_tissue) ? "Shape" : "Guide"
        stage = next
        browsingObjects = App.workbench.focusEditor && !taskPage
    }
    function chooseTray(page) {
        if (stage === "Skin") { browsingObjects = page === "Shape"; return }
        showInspector(page)
    }
    function showInspector(page) {
        if (page === "Inspect") { openEvidence("Selection"); return }
        if (page === "Skin") { switchStage("Skin"); return }
        if (stage === "Skin") switchStage(page === "Guide" ? "VCP" : "SCP")
        navigationDismissed = false
        if (stage === "SCP") skeletonPage = page
        else tissuePage = page
        browsingObjects = page === "Shape" && App.workbench.focusEditor
        if (page === "Shape") evidenceOpen = false
    }
    function runTool(action) { toolStrip.request(action); }
    function beginDrawing(mode) { toolStrip.beginDrawing(mode) }
    function startTransform(mode) {
        runTool(() => {
            if (App.drawingTools.state.active) App.drawingTools.cancel()
            viewport.startModalTransform(mode)
        })
    }
    function chooseTransform(mode) {
        runTool(() => {
            App.drawingTools.cancel()
            App.inspectionTools.cancel()
            window.activeTool = mode
            viewport.forceActiveFocus()
        })
    }
    function saveProject() {
        viewport.forceActiveFocus();
        if (App.runtime.state.path) App.project.saveProject(App.runtime.state.path, "");
        else saveDialog.open();
    }
    onClosing: function(close) {
        if (App.feedback.state.busy || App.reportBrowser.state.busy || reportsDialog.editingDescription) { close.accepted=false; return; }
        if (App.runtime.state.dirty && !closingConfirmed) { close.accepted = false; closeDialog.open(); }
    }
    Action { id: newAction; text: "New project"; enabled: !window.modalOpen; onTriggered: window.runTool(() => { viewport.forceActiveFocus(); App.project.newDocument(); }) }
    Action { id: openAction; text: "Open project…"; enabled: !window.modalOpen; onTriggered: window.runTool(() => { viewport.forceActiveFocus(); openDialog.open(); }) }
    Action { id: saveAction; text: "Save"; enabled: !window.modalOpen; onTriggered: window.saveProject() }
    Action { id: saveAsAction; text: "Save as…"; enabled: !window.modalOpen; onTriggered: { viewport.forceActiveFocus(); saveDialog.open(); } }
    Action { id: importAction; text: "Import mesh…"; enabled: !window.modalOpen; onTriggered: window.runTool(() => importFile.open()) }
    Action { id: skeletonAction; text: "Update Skeleton from Project…"; enabled: !window.modalOpen && !App.runtime.state.editing && !App.runtime.state.waiting; onTriggered: skeletonFile.open() }
    Action { id: assemblyAction; text: "Import Anatomy from Project…"; enabled: !window.modalOpen && !App.runtime.state.editing && !App.runtime.state.waiting; onTriggered: assemblyFile.open() }
    Action { id: undoAction; text: "Undo"; enabled: !window.modalOpen && !window.typing; onTriggered: App.runtime.run("undo",{}) }
    Action { id: redoAction; text: "Redo"; enabled: !window.modalOpen && !window.typing; onTriggered: App.runtime.run("redo",{}) }
    Action { id: tissueAction; text: "Create Tissue"; enabled: !window.modalOpen && !App.runtime.state.waiting && (App.selection.tissueAction.available || false); onTriggered: window.runTool(() => App.construction.createConstruction("tissue.create",{source:App.selection.selectedData.id})) }
    header: ColumnLayout {
        spacing: 0
        Rectangle {
            Layout.fillWidth: true; implicitHeight: 44; color: Theme.chrome
            Rectangle { width: parent.width; height: 1; anchors.bottom: parent.bottom; color: Theme.divider }
            RowLayout {
                anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 10; spacing: 10
                RowLayout {
                    spacing: 8
                    Rectangle {
                        Layout.preferredWidth: 27; Layout.preferredHeight: 27
                        radius: Theme.radius + 1; color: Theme.selection; border.color: Theme.selectionBorder
                        Image { anchors.centerIn: parent; source: "icons/mesh.svg"; sourceSize: Qt.size(16, 16) }
                    }
                    Label { text: "AnthroForge"; font.weight: Font.DemiBold; font.pixelSize: 15; color: Theme.text }
                    Label { objectName: "applicationVersion"; text: Application.version; color: Theme.muted; font.pixelSize: 11 }
                }
                Rectangle { Layout.preferredWidth: 1; Layout.preferredHeight: 20; color: Theme.divider }
                UiMenuBar {
                    background: Item {}
                    UiMenu {
                        title: "File"
                        UiMenuItem { action: newAction }
                        UiMenuItem { action: openAction }
                        RecentProjectsMenu { enabled: !window.modalOpen }
                        UiMenuItem { objectName:"recoverAutosaveMenu"; text:"Recover autosave…"; enabled:!window.modalOpen; onTriggered:App.projectLibrary.showRecovery() }
                        MenuSeparator {}
                        UiMenuItem { action: saveAction }
                        UiMenuItem { action: saveAsAction }
                        MenuSeparator {}
                        UiMenuItem { action: importAction }
                        UiMenuItem { objectName:"assemblyImportMenu"; action: assemblyAction }
                        UiMenuItem { objectName:"skeletonUpdateMenu"; action: skeletonAction }
                        MenuSeparator {}
                        UiMenuItem { objectName:"inspectionReportFolder"; text:"Open inspection report folder"; enabled:!!App.inspectionExport.state.path && !App.inspectionExport.state.busy; onTriggered:App.inspectionExport.showFolder() }
                        UiMenuItem { objectName:"exportInspectionMenu"; text:"Export inspection report…"; enabled:!App.inspectionExport.state.busy && !App.runtime.state.editing; onTriggered:{ viewport.storeCamera(); reportDialog.open(); } }
                    }
                    UiMenu {
                        title: "Edit"
                        UiMenuItem { action: undoAction }
                        UiMenuItem { action: redoAction }
                        MenuSeparator {}
                        UiMenuItem {
                            text: "Create Fiber from geodesic Curve"
                            enabled: App.selection.selectedData.kind === "CURVE" && App.selection.selectedData.engine === "GEODESIC"
                            onTriggered: window.runTool(() => App.construction.createConstruction("fiber.create",{curve:App.selection.selectedId}))
                        }
                        UiMenuItem { text: "Split body along guide"; visible: App.authoring.state.primitive?.kind === "BODY" || !!App.authoring.state.standalone; enabled: viewport.splitTool.canStart; hint: viewport.splitTool.blocker || "Click anywhere along the guide"; onTriggered: window.runTool(() => viewport.splitTool.startFromSelection()) }
                        UiMenuItem { text: "Delete selected"; shortcutHint: keyboard.shortcut("deleteSelection"); enabled: !!App.selection.selectedId && !App.selection.selectedData.readonly; onTriggered: deleteDialog.request(App.selection.selectedId) }
                        MenuSeparator {}
                        UiMenuItem { objectName: "preferencesMenu"; text: "Preferences…"; enabled: !window.modalOpen && !App.runtime.state.editing; onTriggered: preferencesDialog.open() }
                    }
                    UiMenu {
                        title: "View"
                        UiMenuItem { text: "Named cameras"; onTriggered: viewport.openInspection("cameras") }
                        UiMenuItem { objectName:"reconstructionMenu"; text:"Reconstruction"; checkable:true; checked:App.reconstructionPanel.opened; onTriggered:App.reconstructionPanel.setOpen(checked) }
                        UiMenuItem { objectName:"graphEditorMenu"; text:"SCP graph editor"; checkable:true; checked:App.graphEditor.opened; onTriggered:App.graphEditor.setOpen(checked) }
                        UiMenuItem { objectName:"focusEditorMenu"; text:"Focus editor"; checkable:true; checked:App.workbench.focusEditor; onTriggered:App.workbench.setFocusEditor(checked) }
                        UiMenuItem { text: "Show all objects"; onTriggered: App.runtime.run("view.show_all",{}) }
                        UiMenuItem { text: "Frame selected"; shortcutHint: "F"; onTriggered: App.viewport.frameSelection() }
                        UiMenuItem { objectName: "restoreViewMenu"; text: "Restore view"; shortcutHint: keyboard.shortcut("restoreView"); enabled: viewport.canRestoreView; onTriggered: viewport.restoreView() }
                        UiMenuItem { text: "Orthographic"; checkable: true; checked: viewport.orthographic; onTriggered: viewport.orthographic = checked }
                        UiMenuItem { text: "X-ray"; shortcutHint: "Alt+Z"; checkable: true; checked: viewport.xray; onTriggered: viewport.xray = checked }
                        MenuSeparator {}
                        UiMenuItem { text: "Transform handles"; checkable: true; checked: App.runtime.state.handles; onTriggered: App.runtime.run("workspace.update",{handles:checked}) }
                        UiMenuItem { text: "Attachment markers"; checkable: true; checked: App.runtime.state.anchors; onTriggered: App.runtime.run("workspace.update",{anchors:checked}) }
                        UiMenuItem { text: "Performance diagnostics"; checkable: true; checked: App.runtime.state.diagnostics; onTriggered: App.runtime.run("workspace.update",{diagnostics:checked}) }
                        UiMenuItem { text: "Activity panel"; checkable: true; checked: window.activityOpen; onTriggered: window.activityOpen = checked }
                        UiMenuItem { text: "Issues panel"; checkable: true; checked: window.issuesOpen; onTriggered: { window.issuesOpen = checked; if(checked) window.activityOpen = false; } }
                        MenuSeparator {}
                        UiMenuItem { text: "Diagnostics…"; onTriggered: diagnostics.open() }
                        UiMenuItem { text: App.performance.state.recording ? "Stop recording" : "Record performance"; shortcutHint: keyboard.shortcut("recordPerformance"); onTriggered: App.performance.toggle() }
                    }
                    UiMenu {
                        title: "Help"; objectName: "helpMenu"
                        UiMenuItem { objectName: "reportFeedbackMenu"; text: "Report a bug / recommendation…"; shortcutHint: keyboard.shortcut("reportFeedback"); enabled: !window.modalOpen && !App.feedback.state.active; onTriggered: App.feedback.request(window) }
                        UiMenuItem { objectName: "viewReportsMenu"; text: "View reports…"; enabled: !window.modalOpen; onTriggered: reportsDialog.open() }
                        UiMenuItem { text: "Navigation and shortcuts"; onTriggered: helpDialog.open() }
                    }
                }
                Label { text:App.project.documentName; color:Theme.muted; Layout.fillWidth:true; horizontalAlignment:Text.AlignRight; elide:Text.ElideMiddle }
            }
        }
        ToolBar {
            objectName: "workbenchTools"
            Accessible.name: "Workbench tools"
            Layout.fillWidth: true
            leftPadding: Theme.inset; rightPadding: Theme.inset
            topPadding: Theme.compactGap; bottomPadding: Theme.compactGap
            background: Rectangle {
                color: Theme.panel
                Rectangle { width: parent.width; height: 1; anchors.bottom: parent.bottom; color: Theme.divider }
            }
            contentItem: RowLayout {
                spacing: Theme.gap
                StageSelector {
                    activeStage: window.stage; canSwitch: toolStrip.stageSwitchAvailable
                    onChosen: stage => {
                        if (stage !== window.stage) toolStrip.requestStage(() => window.switchStage(stage))
                        else if (!navigationPane.visible) window.switchStage(stage)
                    }
                }
                ToolDivider {}
                ToolIcon {
                    objectName: "menuBarCreate"; visible: window.stage !== "Skin"; text: "Create"; glyph: "plus"
                    onClicked: createChoices.open()
                    UiMenu {
                        id: createChoices; title: "Create"; y: parent.height
                        UiMenuItem { objectName: "createTissueToolbar"; visible: window.stage === "VCP"; action:tissueAction; detail:App.selection.tissueAction.reason || "" }
                        UiMenuItem { objectName: "createPatchSurface"; visible: window.stage === "VCP"; text:"Surface from selection"; enabled:App.construction.surfaceAction.enabled; hint:App.construction.surfaceAction.hint; onTriggered:window.runTool(() => App.construction.createSurface("AUTO")) }
                        UiMenuItem {
                            text: "Create sheet VCP from selected Fibers"; visible: window.stage === "VCP"
                            enabled: App.selection.selectedData.kind === "FIBER" && App.selection.selectedObjects.length > 1
                            onTriggered: window.runTool(() => App.construction.createSheetVcp())
                        }
                        UiMenuItem { text: "Fiber from selected geodesic"; visible: window.stage === "VCP" && App.selection.selectedData.kind === "CURVE" && App.selection.selectedData.engine === "GEODESIC"; onTriggered: window.runTool(() => App.construction.createConstruction("fiber.create",{curve:App.selection.selectedId})) }
                        UiMenuItem { text: "Anchor from selected point"; visible: App.selection.selectedData.kind === "POINT" && !!App.selection.selectedData.guide; onTriggered: window.runTool(() => App.construction.createConstruction("anchor.create",{source:App.selection.selectedId})) }
                        UiMenuItem { objectName: "createPrimitive"; visible: window.stage === "SCP"; text:"Add a primitive…"; onTriggered:window.runTool(() => createMenu.popup()) }
                        UiMenuItem { objectName: "addConstructionPoint"; text:"Add point at cursor"; onTriggered:window.runTool(() => App.construction.createPoint()) }
                        UiMenuItem { objectName: "addCurveAtCursor"; text:"Add curve at cursor"; onTriggered:window.runTool(() => App.drawingTools.addCurve()) }
                        UiMenuItem { objectName: "regularPointPlacement"; text:"Place curve points"; onTriggered:window.beginDrawing("POINTS") }
                        UiMenuItem { objectName: "branchedPointPlacement"; text:"Branch from curve"; enabled:App.runtime.state.object_count > 0; onTriggered:window.beginDrawing("BRANCH") }
                        UiMenuItem { objectName: "drawCurve"; text:"Draw freehand curve"; onTriggered:window.beginDrawing("DRAW") }
                        UiMenuItem { text:"Reference image…"; onTriggered:imageFile.request("",viewport.imageAlignmentAxis) }
                    }
                }
                ToolDivider {}
                ToolIcon { objectName: "rulerTool"; text: "Ruler"; glyph: "ruler"; onClicked: viewport.rulerRequested() }
                ToolIcon { text: "Measurements"; glyph: "measurements"; onClicked: viewport.openInspection("measurements") }
                ToolIcon { objectName: "placeCursor"; text: "Place 3D cursor"; glyph: "cursor"; onClicked: window.beginDrawing("CURSOR") }
                ToolIcon {
                    text: "Selection details"; glyph: "inspect"; enabled: !!App.selection.selectedId
                    onClicked: window.runTool(() => window.showInspector("Inspect"))
                }
                Item { Layout.fillWidth: true }
            }
        }
    }
    SplitView {
        id: panels; anchors.fill: parent; orientation: Qt.Horizontal
        onResizingChanged: if (!resizing) {
            const left = navigationPane.visible ? navigationPane.width : App.workbench.paneWidth("navigation", 290)
            const right = inspectorPane.visible ? inspectorPane.width : App.workbench.paneWidth("inspector", 330)
            App.workbench.savePanes(left, right)
        }
        handle: Rectangle { implicitWidth: 4; color: SplitHandle.hovered || SplitHandle.pressed ? Theme.accent : Theme.background }
        Rectangle {
            id:navigationPane; objectName: "navigationPane"; visible:!App.workbench.focusEditor || (!window.navigationDismissed && (!!window.taskPage || window.browsingObjects))
            SplitView.preferredWidth: App.workbench.paneWidth("navigation", 290); SplitView.minimumWidth: 195; SplitView.maximumWidth: Math.max(315, Math.min(460, window.width * 0.30))
            color: Theme.panel
            ColumnLayout {
                anchors.fill: parent; anchors.margins: Theme.inset; spacing: Theme.gap
                ToolIcon {
                    visible: App.workbench.focusEditor; Layout.alignment: Qt.AlignRight
                    text: "Close navigation"; glyph: "close"
                    onClicked: { window.navigationDismissed = true; window.browsingObjects = false; viewport.forceActiveFocus() }
                }
                SplitView {
                    id: navigator; orientation: Qt.Vertical; Layout.fillWidth: true; Layout.fillHeight: true
                    handle: Rectangle { implicitHeight: 7; color: SplitHandle.hovered || SplitHandle.pressed ? Theme.hover : Theme.panel }
                    ObjectBrowser {
                        id: objects; stage: window.stage; keyboard: window.keyboardManager
                        SplitView.fillHeight: true; SplitView.minimumHeight: 110
                        onImportRequested: importAction.trigger(); onDeleteRequested: entity => deleteDialog.request(entity)
                    }
                    ColumnLayout {
                        spacing: Theme.gap
                        SplitView.preferredHeight: Math.round(navigator.height * 0.56)
                        SplitView.minimumHeight: window.showingTask ? 115 : tray.implicitHeight
                        SplitView.maximumHeight: window.showingTask ? Math.max(115, navigator.height - 120) : tray.implicitHeight
                        StageAreas { id: tray; page: window.showingTask ? window.taskPage : ""; stage: window.stage; onChosen: page => window.runTool(() => window.chooseTray(page)) }
                        Shortcuts { id: shortcuts; objectName: "shortcutPanel"; visible: window.showingTask && window.taskPage === "Shortcuts"; Layout.fillWidth: true; Layout.fillHeight: true; onInspectRequested: window.openEvidence("Shortcut") }
                        GuidingSurfacePane { id: guideLayers; tissueStage: window.stage === "VCP"; objectName: "guidingSurfacePane"; visible: window.showingTask && window.taskPage === "Guide"; Layout.fillWidth: true; Layout.fillHeight: true }
                        SkinPane { objectName: "skinPane"; visible: window.showingTask && window.taskPage === "Skin"; Layout.fillWidth: true; Layout.fillHeight: true; onReportRequested: report => window.openEvidence(report) }
                    }
                }
            }
        }
        Rectangle {
            visible: App.reconstructionPanel.opened && !App.reconstructionPanel.floating
            SplitView.preferredWidth: 320; SplitView.minimumWidth: 290; SplitView.maximumWidth: 520
            color: Theme.panel
            Loader { anchors.fill:parent; anchors.margins:Theme.inset; active:parent.visible; sourceComponent:reconstructionContent }
        }
        ColumnLayout {
            SplitView.fillWidth: true; SplitView.minimumWidth: 300; spacing: 0
            ViewportHeader {
                viewport:viewport; Layout.fillWidth:true
                onTransformRequested: mode => window.chooseTransform(mode)
                onManageRequested:workspaceManager.open()
                onImageRequested:imageFile.request("",viewport.imageAlignmentAxis)
                onOverlaysRequested:overlays.open()
            }
            SplitView {
                id: viewportSplit; orientation: Qt.Vertical
                Layout.fillWidth: true; Layout.fillHeight: true
                handle: Rectangle {
                    objectName: "evidenceResizeHandle"; implicitHeight: 10
                    color: SplitHandle.hovered || SplitHandle.pressed ? Theme.hover : Theme.header
                    activeFocusOnTab: true; Accessible.role: Accessible.Slider; Accessible.name: "Evidence drawer height"
                    Keys.onUpPressed: evidence.SplitView.preferredHeight = Math.min(evidence.SplitView.maximumHeight, evidence.height + 24)
                    Keys.onDownPressed: evidence.SplitView.preferredHeight = Math.max(evidence.SplitView.minimumHeight, evidence.height - 24)
                    Rectangle { anchors.centerIn: parent; width: 36; height: 3; radius: 1.5; color: parent.activeFocus ? Theme.focus : Theme.muted }
                }
                Item {
                    SplitView.fillHeight: true; SplitView.minimumHeight: 96
                    Viewport {
                        id: viewport; objectName: "viewport"; anchors.fill: parent; highlightedPiece: inspector.highlightedPiece
                        toolMode: window.activeTool; keyboard: keyboard; toolSwitchPending: !!toolStrip.pending
                        onImportRequested: importAction.trigger()
                        onOpenRequested: openAction.trigger()
                        onCreateRequested: createMenu.popup()
                        onRulerRequested: window.runTool(() => viewport.openInspection("ruler"))
                    }
                }
                EvidenceDrawer {
                    id: evidence; objectName: "evidenceDrawer"; visible: window.evidenceOpen
                    SplitView.preferredHeight: window.drawerHeight
                    SplitView.minimumHeight: Math.min(130, viewportSplit.height * .4)
                    SplitView.maximumHeight: Math.max(0, viewportSplit.height - 106)
                    onClosed: window.closeEvidence()
                }
            }
            Rectangle { Layout.fillWidth: true; implicitHeight: Math.min(160,window.drawerHeight); visible: window.activityOpen; color: Theme.panel; Activity { anchors.fill: parent; anchors.margins: 10 } }
            Rectangle { Layout.fillWidth: true; implicitHeight: window.drawerHeight; visible: window.issuesOpen; color: Theme.panel; Issues { anchors.fill: parent; anchors.margins: 10 } }
        }
        Rectangle {
            id:inspectorPane
            readonly property bool compactOverview: inspector.detailed && !!inspector.body.piece.id && height < 620
            property bool overviewExpanded: false
            onCompactOverviewChanged: overviewExpanded = false
            visible: window.stage !== "Skin" && !!App.selection.selectedId
            SplitView.preferredWidth: App.workbench.paneWidth("inspector",330); SplitView.minimumWidth: 280; SplitView.maximumWidth: Math.max(280, Math.min(500, window.width * 0.29))
            color: Theme.panel
            ColumnLayout {
                anchors.fill: parent; spacing: 0
                Rectangle {
                    Layout.fillWidth: true; implicitHeight: inspectorHeader.implicitHeight + 2 * Theme.inset
                    color: Theme.header
                    InspectorHeader {
                        anchors.left: parent.left; anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter
                        anchors.leftMargin: Theme.inset; anchors.rightMargin: Theme.inset
                        id: inspectorHeader
                        compactOverview: inspectorPane.compactOverview; overviewExpanded: inspectorPane.overviewExpanded
                        onToggleOverview: inspectorPane.overviewExpanded = !inspectorPane.overviewExpanded
                        onInspectRequested: window.evidenceOpen && evidence.report === "Selection" ? window.closeEvidence() : window.openEvidence("Selection")
                        onCategoryChanged: if (evidence && !window.taskPage && evidence.report === "Selection") window.evidenceOpen = !!selected.id && App.workbench.page(category) === "Inspect"
                        onDeleteRequested: entity => deleteDialog.request(entity)
                        onImageRequested: entity => imageFile.request(entity,viewport.imageAlignmentAxis)
                    }
                }
                UiScrollView {
                    id: overviewScroll; objectName: "pinnedOverview"; visible: !inspectorPane.compactOverview || inspectorPane.overviewExpanded
                    Layout.fillWidth: true
                    Layout.minimumHeight: 0
                    Layout.preferredHeight: overview.implicitHeight ? Math.min(overview.implicitHeight + 2 * Theme.inset, inspectorPane.height * 0.37) : 0
                    paneInset: Theme.inset; topPadding: Theme.inset; bottomPadding: Theme.inset
                    contentHeight: overview.implicitHeight
                    Connections { target: App.selection; function onSelectionChanged() { overviewScroll.contentItem.contentY = 0 } }
                    SelectionEssentials {
                        id: overview; width: overviewScroll.availableWidth
                        editingTissueShape: inspector.detailed && inspector.componentPage === "Shape" && !!inspector.selected.is_tissue
                        selected: inspector.selected; body: inspector.body; tissue: inspector.tissue
                    }
                }
                InspectorNavigation { id: propertyNav; inspector: inspector; tissueStage: window.stage === "VCP" }
                Inspector {
                    id: inspector; objectName: "inspector"; category: inspectorHeader.category; componentPage: propertyNav.currentTopic
                    Layout.fillWidth: true; Layout.fillHeight: true; paneInset: Theme.inset
                    topPadding: Theme.gap; bottomPadding: Theme.inset
                    onGuideRequested: { window.switchStage("VCP"); window.showInspector("Guide") }
                    onContributorRequested: { window.showInspector("Guide"); guideLayers.editContributor() }
                    onInspectRequested: { window.openEvidence("Selection"); evidence.showBlockers() }
                    onControlsRequested: { window.showInspector("Shortcuts"); shortcuts.chooseScope("affected") }
                    onBranchRequested: window.beginDrawing("BRANCH")
                    onDeleteRequested: entity => deleteDialog.request(entity)
                }
            }
        }
    }
    UiDialog {
        id: diagnostics
        title: "Diagnostics"; anchors.centerIn: parent
        modal: false; standardButtons: Dialog.Close
        ColumnLayout {
            ProfileStatus { keyboard: window.keyboardManager }
            UiCheck {
                text: "Show viewport timings"
                checked: App.runtime.state.diagnostics
                onClicked: App.runtime.run("workspace.update", {diagnostics: checked})
            }
        }
    }
    Component { id:reconstructionContent; ReconstructionPane {} }
    // The editor window exists only while it is open: a shown-then-hidden window would keep Qt from
    // quitting once the other windows close, leaving a windowless process.
    Loader { id: graphEditorLoader; active: App.graphEditor.opened; sourceComponent: Component { GraphEditorWindow {} } }
    Window {
        id:reconstructionWindow; title:"Reconstruction"; width:420; height:700; minimumWidth:320; minimumHeight:400
        color:Theme.panel; visible:App.reconstructionPanel.opened && App.reconstructionPanel.floating
        onClosing:function(event) { event.accepted=false; App.reconstructionPanel.setOpen(false); }
        Loader { anchors.fill:parent; anchors.margins:Theme.inset; active:reconstructionWindow.visible; sourceComponent:reconstructionContent }
    }
    footer: ColumnLayout {
        spacing: 0
        WorkbenchToolStrip {
            id: toolStrip; showSelectionTools: window.stage !== "Skin" && !window.guideToolActive; viewport: viewport; tissue: inspector.tissue; keyboard: window.keyboardManager
            Layout.fillWidth: true
        }
        WorkbenchStatus { Layout.fillWidth: true; windowState: window; onDetailsRequested: messageDialog.open() }
    }
    UiNotice { text: App.runtime.state.message || "" }
    ToastOverlay { bottomInset: window.footer.height }
    UiMenu {
        id: createMenu
        UiMenuItem { text: "Box"; onTriggered: App.authoring.create("BODY","BOX") }
        UiMenuItem { text: "Cylinder"; onTriggered: App.authoring.create("BODY","CYLINDER") }
        UiMenuItem { text: "Capsule"; onTriggered: App.authoring.create("BODY","CAPSULE") }
        UiMenuItem { text: "Segment chain"; onTriggered: App.authoring.create("SEGMENT_CHAIN","CAPSULE") }
        UiMenu {
            title: "Build from curves"
            UiMenuItem { text: "Ordered curve loft"; onTriggered: App.authoring.create("LOFT","CAPSULE") }
        }
        MenuSeparator {}
        UiMenuItem { text: "Import mesh…"; onTriggered: importFile.open() }
    }
    ReferenceImageDialog { id: imageFile }
    FileDialog { id: reportDialog; title: "Export inspection report"; fileMode: FileDialog.SaveFile; defaultSuffix: "afinspection.zip"; nameFilters: ["Inspection report (*.afinspection.zip)"]; onAccepted: App.inspectionExport.start(selectedFile.toString()) }
    WorkspaceManager { id: workspaceManager }
    Popup {
        id: overlays; x: Math.max(0,window.width-650); y: 110; padding: 14
        background: Rectangle { color: Theme.panel; border.color: Theme.border; radius: 6 }
        ColumnLayout {
            Label { text: "Viewport display"; color: Theme.muted; font.pixelSize: 10 }
            Label { text: "Mirrored instances"; color: Theme.muted }
    UiCombo {
        objectName: "mirrorDisplay"; Layout.fillWidth: true
        model: ["Both sides", "Source only", "Mirror only"]
        currentIndex: Math.max(0,["BOTH","SOURCE","MIRROR"].indexOf(App.runtime.state.mirror_display || "BOTH"))
        onActivated: App.runtime.run("workspace.update",{mirror_display:["BOTH","SOURCE","MIRROR"][currentIndex]})
    }
            Label { text: "Skin"; color: Theme.muted }
        UiCombo {
            objectName:"skinDisplay"; Layout.fillWidth:true; textRole:"label"; valueRole:"id"
            model:[{id:"AUTO",label:"Follow Draft / Final mode"},{id:"TOPOLOGY",label:"Show topology"},{id:"FINAL",label:"Show final skin"},{id:"NONE",label:"Hide skin"}]
            currentIndex:indexOfValue(App.skinPanel.state.display || "AUTO")
            onActivated:App.runtime.run("workspace.update",{skin_display:currentValue})
        }
    UiCheck {
        text: "Show drawing layer"
        checked: !!App.skinPanel.state.showDrawingLayer
        onClicked: App.runtime.run("workspace.update", {show_scp_guide:checked})
    }
            UiCheck { text: "Transform handles"; checked: App.runtime.state.handles; onClicked: App.runtime.run("workspace.update",{handles:checked}) }
            UiCheck { text: "Attachment markers"; checked: App.runtime.state.anchors; onClicked: App.runtime.run("workspace.update",{anchors:checked}) }
            UiCheck { text: "Performance diagnostics"; checked: App.runtime.state.diagnostics; onClicked: App.runtime.run("workspace.update",{diagnostics:checked}) }
        }
    }
    ShortcutHelp { id: helpDialog; keyboard: window.keyboardManager; anchors.centerIn: parent }
    FeedbackDialog { id: feedbackDialog; anchors.centerIn: parent }
    ReportBrowser { id: reportsDialog; anchors.centerIn: parent }
    UiDialog { id: messageDialog; title: "Last operation"; modal: true; anchors.centerIn: parent; width: Math.min(560, window.width-80); standardButtons: Dialog.Close; Label { width: parent.width; text: App.runtime.state.message; wrapMode: Text.WrapAnywhere; color: Theme.text } }
    FileDialog { id: importFile; title: "Import primitive mesh"; nameFilters: ["Meshes and graph SCPs (*.obj *.stl *.ply *.afgraph)", "Mesh files (*.obj *.stl *.ply)", "Graph SCP (*.afgraph)"]; onAccepted: { window.chosenImport = selectedFile.toString(); importUnits.currentIndex = 0; importOptions.open(); } }
    FileDialog { id: openDialog; title: "Open AnthroForge project"; nameFilters: ["AnthroForge projects (*.anthroforge *.anthroforgex)"]; onAccepted: App.project.requestDocument(selectedFile.toString()) }
    FileDialog {
        id: saveDialog; title: "Save AnthroForge project"; fileMode: FileDialog.SaveFile
        defaultSuffix:selectedNameFilter.index === 1 ? "anthroforgex" : "anthroforge"
        nameFilters:["AnthroForge project (*.anthroforge)", "AnthroForge project with skin checkpoints (*.anthroforgex)"]
        onAccepted:App.project.saveProject(selectedFile.toString(),"")
        onRejected:App.project.cancelSaveWait()
    }
    UiDialog {
        id: importOptions; objectName: "importOptions"; title: "Import primitive"; modal: true; anchors.centerIn: parent; width: 420
        ColumnLayout {
            anchors.fill: parent
            Label { text: window.chosenImport; Layout.fillWidth: true; elide: Text.ElideMiddle; color: Theme.muted; ToolTip.visible: pathHover.hovered; ToolTip.text: text; HoverHandler { id: pathHover } }
            Label { text: "Source units (required)"; visible: !window.chosenGraph }
            UiCombo { id: importUnits; visible: !window.chosenGraph; Layout.fillWidth: true; model: ["Choose source units…","Metres","Centimetres","Millimetres"] }
            Label { text: "Parent SCP"; visible: App.selection.treeRows.length > 0 }
            UiCombo { id: importParent; visible: App.selection.treeRows.length > 0; Layout.fillWidth: true; model: App.selection.treeRows.filter(row => !row.is_control); textRole: "name"; valueRole: "id"; currentIndex: Math.max(0,indexOfValue(App.selection.selectedId)) }
            UiCheck { id: sourceYUp; visible: !window.chosenGraph; text: "Convert Y-up source to Z-up" }
            Label { text: window.chosenGraph ? "A graph SCP from the SCP graph editor: its deformed surface becomes one SCP, placed where the bone sits in its source file." : "One SCP per file. Geometry only; materials and textures are ignored."; Layout.fillWidth: true; wrapMode: Text.WordWrap; color: Theme.muted }
            RowLayout {
                Item { Layout.fillWidth: true }
                UiButton { text: "Cancel"; onClicked: importOptions.close() }
                UiButton {
                    text: "Import"; enabled: window.chosenGraph || importUnits.currentIndex > 0
                    onClicked: { App.project.importMesh(window.chosenImport,window.chosenGraph ? 1 : [0,1,.01,.001][importUnits.currentIndex],App.selection.treeRows.length ? importParent.currentValue : "",sourceYUp.checked && !window.chosenGraph); importOptions.close(); }
                }
            }
        }
    }
    UiDialog {
        id: saveChoice; title: "Calculations are still running"; modal: true; anchors.centerIn: parent; closePolicy: Popup.NoAutoClose
        ColumnLayout {
            Label { text: "Choose the document revision to save." }
            UiButton { text: "Wait for queued calculations, then save"; Layout.fillWidth: true; onClicked: { saveChoice.close(); App.project.saveProject(window.blockedSavePath,"wait"); } }
            UiButton { text: "Save latest committed revision"; Layout.fillWidth: true; onClicked: { saveChoice.close(); App.project.saveProject(window.blockedSavePath,"checkpoint"); } }
            UiButton { text: "Cancel save"; Layout.fillWidth: true; onClicked: { saveChoice.close(); App.project.cancelSaveWait(); } }
        }
    }
    UiDialog {
        id: waitingDialog; title: "Finishing project operation"; modal: true; anchors.centerIn: parent; closePolicy: Popup.NoAutoClose
        visible: App.runtime.state.waiting
        ColumnLayout {
            BusyIndicator { running: true; Layout.alignment: Qt.AlignHCenter }
            Label { text: "Waiting for calculations or file preparation to finish.\nYou can switch to another application while AnthroForge works." }
            UiButton { text: "Cancel waiting"; onClicked: App.project.cancelSaveWait() }
        }
    }
    UiDialog {
        id: discardDialog; objectName: "discardDialog"; title: "Unsaved changes"; modal: true; anchors.centerIn: parent
        ColumnLayout {
            Label { text: "Save the current project before replacing it, or discard its changes."; width: 330; wrapMode: Text.WordWrap }
            UiButton { text: "Save and continue"; Layout.fillWidth: true; onClicked: { discardDialog.close(); App.project.afterSave(window.replacementPath); window.saveProject(); } }
            UiButton { text: "Discard and continue"; Layout.fillWidth: true; onClicked: { discardDialog.close(); App.project.replaceDocument(window.replacementPath); } }
            UiButton { text: "Cancel"; Layout.fillWidth: true; onClicked: discardDialog.close() }
        }
    }
    UiDialog {
        id: closeDialog; title: "Close with unsaved changes?"; modal: true; anchors.centerIn: parent
        standardButtons: Dialog.Save | Dialog.Discard | Dialog.Cancel
        Label { text: "Save your project to keep these changes." }
        onAccepted: { App.project.afterSave("@close"); window.saveProject(); }
        onDiscarded: { window.closingConfirmed = true; window.close(); }
    }
    Connections {
        target: App.project
        function onSaveChoiceRequested(path) { window.blockedSavePath = path; saveChoice.open(); }
        function onDiscardRequested(path) { window.replacementPath = path; discardDialog.open(); }
        function onCloseReady() { window.closingConfirmed = true; window.close(); }
    }
    DeleteDialog { id: deleteDialog }
    PreferencesDialog { id: preferencesDialog }
    RecoveryDialog { id: recoveryDialog }
    Connections { target:App.projectLibrary; function onRecoveryRequested() { recoveryDialog.open(); } }
    SurfaceGroupingDialog { id: surfaceGrouping }
    FileDialog { id:replacementFile; objectName:"replacementFile"; title:window.replacingGraph ? "Replace graph SCP source" : "Replace imported source mesh"; nameFilters:window.replacingGraph ? ["Graph SCP (*.afgraph)"] : ["Wavefront mesh (*.obj)"]; onAccepted:App.meshReplacement.assess(selectedFile.toString()); onRejected:App.meshReplacement.cancel() }
    TissueSourcePicker { id:tissueSourcePicker }
    ReplacementReview { id:tissueRetargetReview; objectName:"tissueRetargetReview"; service:App.tissueRetarget }
    MeshReplacementReview { id:meshReplacementReview; onChooseFile:replacementFile.open() }
    SkeletonUpdateDialog { id: skeletonUpdateDialog }
    VariantReviewDialog {}
    ReconstructionCompareDialog {}
    FileDialog { id:skeletonFile; title:"Update Skeleton from Project"; nameFilters:["AnthroForge projects (*.anthroforge *.anthroforgex)"]; onAccepted:App.skeletonPanel.inspect(selectedFile.toString()) }
    FileDialog { id:assemblyFile; title:"Import Anatomy from Project"; nameFilters:["AnthroForge projects (*.anthroforge *.anthroforgex)"]; onAccepted:App.assemblyPanel.inspect(selectedFile.toString()) }
    AssemblyDialog { id:assemblyDialog }
    FiberPinReview { id:pinRepairDialog }
    Connections { target:App.issuePanel; function onPinReviewRequested(curve) { pinRepairDialog.request(curve); } }
    KeyboardManager {
        id: keyboard; window: window; blocked: window.modalOpen || App.runtime.state.waiting; transforming: viewport.transforming; snapping: viewport.snapping
        numericEditing: App.numericEdits.active
        capabilities: ({transform:viewport.transformAvailable})
        onRequested: command => window.dispatchShortcut(command)
        onCanceled: {
            viewport.cancelTransform()
            if (App.drawingTools.state.mode === "DRAW" && App.drawingTools.state.painting)
                App.drawingTools.clearStroke()
            App.tissuePainting.cancelStroke()
        }
        onOffsetRequested: steps => viewport.surfaceOffset(steps)
        onOffsetReset: viewport.resetSurfaceOffset()
    }
    readonly property var shortcutCommands: ({
        new: () => newAction.trigger(), open: () => openAction.trigger(), save: () => saveAction.trigger(),
        saveAs: () => saveAsAction.trigger(), importMesh: () => importAction.trigger(),
        undo: () => undoAction.trigger(), redo: () => redoAction.trigger(),
        deleteSelection: () => deleteDialog.request(App.selection.selectedId), frame: () => App.viewport.frameSelection(),
        move: () => chooseTransform("Move"), rotate: () => chooseTransform("Rotate"), scale: () => chooseTransform("Scale"),
        grab: () => startTransform("Move"), turn: () => startTransform("Rotate"), resize: () => startTransform("Scale"),
        viewX: () => viewport.setView("Right"), viewY: () => viewport.setView("Front"), viewZ: () => viewport.setView("Top"),
        restoreView: () => viewport.restoreView(),
        recordPerformance: () => App.performance.toggle(),
        reportFeedback: () => App.feedback.request(window),
        confirm: () => { if (!toolStrip.pending) viewport.confirmTransform(); },
        removeLastPoint: () => { if (!toolStrip.pending) App.drawingTools.removeLast(); },
        projection: () => viewport.orthographic = !viewport.orthographic, xray: () => viewport.xray = !viewport.xray,
        cancel: () => {
            if (toolStrip.pending) { toolStrip.keepEditing(); return; }
            if (viewport.splitTool.owner) { viewport.splitTool.stop(true); viewport.forceActiveFocus(); return }
            if (viewport.insertPointTool) { viewport.insertPointTool = false; viewport.forceActiveFocus(); return }
            if (App.drawingTools.state.active) { App.drawingTools.cancel(); return; }
            App.viewport.cancelViewportTools()
            viewport.cancelTransform()
            viewport.anchorMode = ""
            viewport.forceActiveFocus()
        }
    })
    function dispatchShortcut(command) {
        if(!keyboard.commandEnabled(command)) return;
        if(command==="cancel" && window.activeFocusItem?.cancelEdit) { window.activeFocusItem.cancelEdit(); return; }
        const action = shortcutCommands[command];
        if (action) action();
    }
}
