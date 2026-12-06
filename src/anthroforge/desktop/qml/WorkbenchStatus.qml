import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: bar
    required property var windowState
    signal detailsRequested()
    color: Theme.chrome; implicitHeight: 35
    Rectangle { width: parent.width; height: 1; color: Theme.divider }
    RowLayout {
        anchors.fill:parent; anchors.leftMargin:Theme.inset; anchors.rightMargin:Theme.inset; spacing:Theme.compactGap
        UiButton { objectName:"activityToggle"; text:"Activity"+(bar.windowState.activeJobCount ? " ("+bar.windowState.activeJobCount+")" : ""); flatStyle:true; checked:bar.windowState.activityOpen; onClicked:{ bar.windowState.activityOpen=!bar.windowState.activityOpen; if(bar.windowState.activityOpen) bar.windowState.issuesOpen=false; } }
        UiButton { objectName:"issuesToggle"; text:"Issues ("+(App.issuePanel.state.count || 0)+")"; flatStyle:true; visible:(App.issuePanel.state.count || 0)>0 || bar.windowState.issuesOpen; checked:bar.windowState.issuesOpen; hint:App.issuePanel.state.summary || "Review issues and suggested repairs"; onClicked:{ bar.windowState.issuesOpen=!bar.windowState.issuesOpen; if(bar.windowState.issuesOpen) bar.windowState.activityOpen=false; } }
        UiButton {
            text: "Calculation"; objectName: "calculationToggle"; flatStyle: true
            onClicked: calculation.open()
            Popup {
                id: calculation
                x: 0; y: -height - Theme.gap
                width: 245; padding: Theme.inset
                background: Rectangle { color: Theme.panel; border.color: Theme.border; radius: Theme.radius }
                ColumnLayout {
                    anchors.fill: parent; spacing: Theme.gap
                    Label { text: "Calculation"; font.bold: true; color: Theme.text }
                    UiCheck { objectName:"attachmentsEnabled"; text:"Attachments"; checked:App.runtime.state.attachments; enabled:!App.runtime.state.waiting; onClicked:App.runtime.run("attachments.enable",{enabled:checked}) }
                    Label { text:"Update policy"; color:Theme.muted }
                    UiEnumCombo { objectName:"projectUpdateMode"; Layout.fillWidth:true; codes:["LIVE","ON_RELEASE","MANUAL"]; value:App.runtime.state.mode; hint:"Choose when dependent geometry updates"; onChosen:code=>App.runtime.run("update_mode",{mode:code}) }
                    UiButton { objectName:"recalculate"; text:"Recalculate"; hint:"Update pending geometry"; enabled:!App.runtime.state.waiting; onClicked:App.runtime.run("evaluate",{}) }
                }
            }
        }
        Label { text:bar.windowState.activeJobCount ? "Calculating…" : bar.windowState.jobFailed ? "See Activity for failed jobs" : ""; color:bar.windowState.jobFailed ? Theme.danger : Theme.muted; Layout.fillWidth:true; elide:Text.ElideRight }
        UiButton { objectName:"operationDetails"; text:"Last operation"; flatStyle:true; visible:!!App.runtime.state.message; hint:App.runtime.state.message || "Last operation"; onClicked:bar.detailsRequested() }
        Label {
            text:App.runtime.state.dirty ? "Unsaved changes" : App.runtime.state.path ? "Saved" : ""; visible: !!text; color:App.runtime.state.dirty ? Theme.accent : Theme.muted
            HoverHandler { id:saveHover }
            ToolTip.visible:saveHover.hovered; ToolTip.delay:500
            ToolTip.text:App.runtime.state.object_count+" objects · Revision "+App.runtime.state.revision+"\nDisplay units: "+App.runtime.state.display_units
        }
    }
}
