import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: review
    required property var state
    property var graph: ({})
    property int root: -1
    property int edge: -1
    readonly property string revision: (state.token || "") + "/" + state.revision + "/" + state.ready
    onRevisionChanged: {
        graph = state.graph || ({})
        edge = -1
        root = terminals()[0] ?? -1
    }
    function revise(action) {
        const args = {token:state.token, action:action, index:edge}
        if (root >= 0) args.root = root
        App.runtime.run("membrane.mcs.review", args)
    }
    function terminals() {
        const counts = Array(graph.positions?.length || 0).fill(0)
        for (const e of graph.edges || []) { counts[e[0]]++; counts[e[1]]++ }
        return counts.map((n,i) => n === 1 ? i : -1).filter(i => i >= 0)
    }
    Layout.fillWidth: true
    spacing: Theme.gap
    Label {
        text: review.root < 0 ? "Cut a loop to choose a starting point." : "The arrow starts at the yellow point."
        Layout.fillWidth: true
        wrapMode: Text.Wrap
    }
    UiCombo {
        objectName: "mcsStart"
        visible: review.root >= 0
        hint: "Choose a starting point"
        model: review.terminals().map(i => "Point " + i + "   " + review.graph.positions[i].map(v => Math.round(v * 1000)).join(", ") + " mm")
        currentIndex: review.terminals().indexOf(review.root)
        Layout.fillWidth: true
        onActivated: index => {
            review.root = review.terminals()[index]
            App.drawingTools.highlightDirection(review.root, review.edge)
        }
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
        title: "Edit proposal"
        expanded: review.root < 0
        Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            text: "Choose a segment to highlight it. Cutting keeps the part with the starting point."
        }
        UiCombo {
            model: (review.graph.edges || []).map(row => row.join(" to "))
            Layout.fillWidth: true
            currentIndex: review.edge
            displayText: review.edge < 0 ? "Select segment" : currentText
            onActivated: index => {
                review.edge = index
                App.drawingTools.highlightDirection(review.root, review.edge)
            }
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
