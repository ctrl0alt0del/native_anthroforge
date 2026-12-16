import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: review
    required property var state
    readonly property var graph: state.graph || ({})
    readonly property int root: graph.root ?? -1
    readonly property int edge: graph.edge ?? -1
    onEdgeChanged: if (edge >= 0) editing.expanded = true
    function revise(action) {
        const args = {token:state.token, action:action, index:edge}
        if (root >= 0) args.root = root
        App.runtime.run("membrane.mcs.review", args)
    }
    readonly property var tips: graph.terminals || []
    Layout.fillWidth: true
    spacing: Theme.gap
    Label {
        text: review.root < 0 ? "Cut a loop to choose a starting point." : "Pick an endpoint on the sheet to set the start."
        Layout.fillWidth: true
        wrapMode: Text.Wrap
    }
    UiCombo {
        objectName: "mcsStart"
        visible: review.root >= 0
        hint: "Choose a starting point"
        model: review.tips.map(i => "Start at point " + (i + 1))
        currentIndex: review.tips.indexOf(review.root)
        Layout.fillWidth: true
        onActivated: index => App.drawingTools.highlightDirection(review.tips[index], review.edge)
    }
    UiButton {
        Layout.fillWidth: true
        primary: true
        objectName: "acceptDirections"
        text: "Accept directions"
        enabled: review.root >= 0
        onClicked: App.runtime.run("membrane.mcs.accept", {token:review.state.token, root:review.root})
    }
    UiSection {
        id: editing
        title: "Edit proposal"
        expanded: review.root < 0
        Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            text: "Pick a segment on the sheet. Cutting keeps the side with the start."
        }
        UiCombo {
            model: (review.graph.edges || []).map(row => row.map(i => i + 1).join(" to "))
            Layout.fillWidth: true
            currentIndex: review.edge
            displayText: review.edge < 0 ? "Select segment" : currentText
            onActivated: index => App.drawingTools.highlightDirection(review.root, index)
        }
        UiButton {
            text: "Cut segment"
            Layout.fillWidth: true
            enabled: review.edge >= 0
            onClicked: review.revise("cut")
        }
        UiButton {
            Layout.fillWidth: true
            text: "Restore omitted arms"
            onClicked: review.revise("restore")
        }
        UiButton {
            Layout.fillWidth: true
            text: "Reset proposal"
            onClicked: review.revise("reset")
        }
    }
}
