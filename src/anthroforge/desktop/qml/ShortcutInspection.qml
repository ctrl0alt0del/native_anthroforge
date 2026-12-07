import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: inspector
    required property var adapter
    property string attachmentKey: ""
    property int formulaIndex: -1
    readonly property string shortcut: adapter.shortcutKey
    onShortcutChanged: { topics.index = 0; attachmentKey = ""; formulaIndex = -1 }
    onVisibleChanged: adapter.activate(visible)
    Component.onCompleted: adapter.activate(visible)
    spacing: Theme.gap
    RowLayout {
        Layout.fillWidth: true; spacing: Theme.compactGap
        ShortcutPages {
            id: topics; objectName: "evidenceTopics"; Accessible.name: "Shortcut report"
            topics: ["Anatomy", "Attachments", "Formulas", "Compare", "Updates"]
            onCurrentChanged: if (reportScroll.contentItem) reportScroll.contentItem.contentY = 0
        }
        ToolIcon {
            objectName: "shortcutShowEffects"; text: "Show effects"; glyph: checked ? "eye" : "eye-off"
            visible: topics.current === "Anatomy"; checked: !!inspector.adapter.state.showEffects
            hint: "Gold: direct · Cyan: downstream · Green: authored anchors · Pink: effective anchors"
            onClicked: inspector.adapter.showEffects(!checked)
        }
    }
    UiScrollView {
        id: reportScroll; Layout.fillWidth: true; Layout.fillHeight: true
        contentWidth: availableWidth
        ColumnLayout {
            width: Math.min(reportScroll.availableWidth, 680); spacing: Theme.gap
            ShortcutComparison { visible: topics.current === "Compare"; shortcut: inspector.adapter.shortcutKey }
            ShortcutDetail { visible: topics.current === "Updates"; label: "Update"; value: inspector.adapter.state.status || "Unavailable" }
            UiSection {
                title: "Affected anatomy"; inlineContent: true; visible: topics.current === "Anatomy"
                UiField { visible: !!text || (inspector.adapter.state.total || 0) > 5; Layout.fillWidth: true; placeholderText: "Search affected objects and outputs"; onTextChanged: inspector.adapter.filter(text) }
                ListView {
                    objectName: "shortcutEffectList"; Layout.fillWidth: true; Layout.preferredHeight: Math.max(110, reportScroll.availableHeight - 98)
                    model: inspector.adapter.affected; clip: true; ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }
                    delegate: ColumnLayout {
                        required property string label
                        required property string detail
                        required property string target
                        width: ListView.view.width-14; height: 52; spacing: 0
                        RowLayout {
                            Layout.fillWidth: true
                            Label { text: label; color: Theme.text; elide: Text.ElideMiddle; Layout.fillWidth: true }
                            UiButton { glyph: "frame"; hint: "Navigate to object or driver"; onClicked: inspector.adapter.navigate(target,true) }
                        }
                        Label { text: detail; elide: Text.ElideRight; color: Theme.muted; font.pixelSize: 10; Layout.fillWidth: true; ToolTip.text: detail; ToolTip.visible: hovered.hovered; HoverHandler { id: hovered } }
                    }
                }
                RowLayout {
                    UiButton { text: "‹"; enabled: (inspector.adapter.state.offset || 0)>0; onClicked: inspector.adapter.page(-1) }
                    Label { text: String(inspector.adapter.state.total || 0)+" potential outputs"; color: Theme.muted; Layout.fillWidth: true }
                    UiButton { text: "›"; enabled: (inspector.adapter.state.offset || 0)+50<(inspector.adapter.state.total || 0); onClicked: inspector.adapter.page(1) }
                }
            }
            UiSection {
                title: "Formula values"; inlineContent: true; visible: topics.current === "Formulas"
                Label { visible: !(inspector.adapter.state.formulas || []).length; text: "This shortcut has no formulas."; color: Theme.muted }
                ListView {
                    visible: count > 0; objectName: "shortcutFormulaEvidence"; Layout.fillWidth: true; Layout.preferredHeight: Math.max(110, reportScroll.availableHeight - 98)
                    model: inspector.adapter.state.formulas || []; clip: true; ScrollBar.vertical: ScrollBar { policy: ScrollBar.AlwaysOn }
                    delegate: ShortcutFormulaEvidence {
                        required property int index
                        required property var modelData
                        value: modelData; adapter: inspector.adapter; width: ListView.view.width - Theme.inset
                        expanded: index === inspector.formulaIndex; onToggled: inspector.formulaIndex = expanded ? -1 : index
                    }
                }
            }
            UiSection {
                title: "Attachment effects"; inlineContent: true; visible: topics.current === "Attachments"
                ShortcutDetail { label: "Policy"; value: inspector.adapter.state.policy?.captured ? "Captured for the active edit" : "Prospective · no temporary anchors" }
                ShortcutDetail { label: "Backsolve"; value: inspector.adapter.state.policy?.policy?.backsolve ? "Preserve owner anchor by translation" : "Off · existing bindings still retained" }
                Label { visible: !(inspector.adapter.state.policy?.rows || []).length; text: "No descendant attachments in scope."; color: Theme.muted }
                ListView {
                    visible: count > 0; Layout.fillWidth: true; Layout.preferredHeight: Math.max(110, reportScroll.availableHeight - 98); clip: true
                    model: inspector.adapter.state.policy?.rows || []; ScrollBar.vertical: ScrollBar { policy: ScrollBar.AlwaysOn }
                    delegate: ColumnLayout {
                        required property var modelData
                        width: ListView.view.width-14; height: implicitHeight; spacing: Theme.compactGap
                        UiButton {
                            text: modelData.name; checked: inspector.attachmentKey === modelData.target
                            flatStyle: true; alignLeft: true; Layout.fillWidth: true
                            glyph: checked ? "chevron-down" : "chevron-right"
                            onClicked: inspector.attachmentKey = inspector.attachmentKey === modelData.target ? "" : modelData.target
                        }
                        ShortcutDetail { visible: inspector.attachmentKey === modelData.target; label: "Authored"; value: [modelData.authored.parent_mode,modelData.authored.child_mode,modelData.authored.follow_rotation ? "Follow rotation" : "No rotation",modelData.authored.strategy].join(" · ") }
                        ShortcutDetail { visible: inspector.attachmentKey === modelData.target; label: "Override"; value: modelData.override ? [modelData.override.parent_anchor,modelData.override.child_anchor,modelData.override.follow_rotation,modelData.override.strategy].join(" · ") : "Keep authored settings" }
                        ShortcutDetail { visible: inspector.attachmentKey === modelData.target; label: "Binding"; value: modelData.effective ? "Effective binding captured" : modelData.binding_available ? "Authored binding retained" : "No authored binding" }
                        ShortcutDetail { visible: inspector.attachmentKey === modelData.target; label: "Effective"; value: modelData.effective ? [modelData.effective.parent_mode,modelData.effective.child_mode,modelData.effective.follow_rotation ? "Follow rotation" : "No rotation",modelData.effective.strategy].join(" · ") : "Unavailable until captured" }
                        UiButton { visible: inspector.attachmentKey === modelData.target; text: "Locate"; onClicked: inspector.adapter.navigate(modelData.target,true) }
                    }
                }
            }
            UiSection {
                title: "Update details"; inlineContent: true; visible: topics.current === "Updates"
                ShortcutDetail { label: "Published"; value: String(inspector.adapter.state.progress?.updated_outputs || 0)+" outputs · not a count of spatial changes" }
                ShortcutDetail { label: "Jobs"; value: (inspector.adapter.state.progress?.jobs || []).map(job => job.label+" · "+job.state).join("; ") || "No related active jobs" }
                ShortcutDetail { label: "Failure"; value: (inspector.adapter.state.progress?.failures || []).join("; ") || "None" }
                ListView {
                    Layout.fillWidth: true; Layout.preferredHeight: Math.max(110, reportScroll.availableHeight - 98); clip: true
                    visible: count > 0; model: inspector.adapter.state.progress?.blockers || []; ScrollBar.vertical: ScrollBar { policy: ScrollBar.AlwaysOn }
                    delegate: ColumnLayout {
                        required property var modelData
                        width: ListView.view.width-14; height: 56
                        Label { text: modelData.name+" · "+modelData.output; color: Theme.text; elide: Text.ElideMiddle; Layout.fillWidth: true }
                        Label { text: modelData.error || (modelData.blocked ? "Blocked dependency" : modelData.update_mode+" · "+modelData.status); color: Theme.muted; elide: Text.ElideRight; Layout.fillWidth: true }
                        TapHandler { onTapped: inspector.adapter.navigate(modelData.owner,false) }
                    }
                }
            }
        }
    }
}
