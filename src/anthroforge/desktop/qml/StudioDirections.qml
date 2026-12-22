import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property var editor
    Layout.fillWidth: true
    readonly property var config: editor.opts.directions || ({mode:"Shared",pairs:[],dividers:[]})
    readonly property var pairs: config.pairs
    function change(values) {
        editor.service.change("directions",Object.assign({},config,values))
    }
    Label { text: "Regions"; color: Theme.muted; Layout.topMargin: Theme.gap }
    RowLayout {
        spacing: Theme.compactGap
        Repeater {
            model: ["Shared","Grouped","Separate"]
            UiButton {
                required property string modelData
                required property int index
                Layout.fillWidth: true
                Layout.preferredWidth: 92
                Layout.preferredHeight: 58
                checked: panel.config.mode === modelData
                Accessible.name: modelData
                onClicked: panel.change({mode:modelData})
                Column {
                    anchors.centerIn: parent; spacing: Theme.compactGap
                    Row {
                        id: diagram
                        readonly property int blocks: [1,2,4][index]
                        anchors.horizontalCenter: parent.horizontalCenter; spacing: 3
                        Repeater {
                            model: diagram.blocks
                            Rectangle { height: 14; width: 48/diagram.blocks-3; radius: 3; color: Theme.accent }
                        }
                    }
                    Label { text: modelData; color: Theme.text; font.pixelSize: 11 }
                }
            }
        }
    }
    RowLayout {
        Layout.topMargin: Theme.gap
        Label { text: "Attachment pairs"; Layout.fillWidth: true; color: Theme.text; font.weight: Font.DemiBold }
        UiButton { text: "+ Pair"; checked: editor.tool === "Pair"; onClicked: editor.tool = checked ? "Orbit" : "Pair" }
    }
    Label {
        Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.muted
        text: editor.tool === "Pair" ? "Pick both ends of the origin, then both ends of the insertion on the rim." :
              panel.pairs.length ? "Hover to trace a pair. Click to pin it." : "Optional. Add a pair to show flow across the sheet."
    }
    GridLayout {
        columns: 5; columnSpacing: Theme.compactGap; rowSpacing: Theme.compactGap
        Layout.fillWidth: true
        Repeater {
            model: panel.pairs
            UiButton {
                required property int index
                required property var modelData
                text: modelData.id
                Layout.fillWidth: true
                checked: editor.pinned === index
                onHoveredChanged: editor.trace = hovered ? index : -1
                onClicked: editor.pinned = checked ? -1 : index
                Rectangle { height: 2; width: parent.width*.65; anchors.horizontalCenter: parent.horizontalCenter; anchors.bottom: parent.bottom; color: Theme.guideInk }
            }
        }
    }
    UiButton {
        visible: panel.pairs.length > 1 && panel.config.mode !== "Shared"
        text: "Draw divider  ·  " + panel.config.dividers.length + " / " + (panel.pairs.length-1)
        checked: editor.tool === "Divider"
        onClicked: editor.tool = checked ? "Orbit" : "Divider"
        Layout.fillWidth: true
    }
    UiButton {
        visible: editor.pinned >= 0 && editor.pinned < panel.pairs.length && panel.config.mode === "Grouped"
        text: "Join with preceding group"
        enabled: editor.pinned > 0
        Layout.fillWidth: true
        onClicked: {
            const list = panel.pairs.slice()
            list[editor.pinned] = Object.assign({},list[editor.pinned],{group:list[editor.pinned-1].group})
            panel.change({pairs:list})
        }
    }
    CheckBox {
        text: "Use axes for topology"
        checked: !!panel.config.enabled
        enabled: !!panel.pairs.length
        onClicked: panel.change({enabled:checked})
    }
    Repeater {
        model: ["Arrows","Attachment spans","Dividers"]
        Switch {
            required property int index
            required property string modelData
            text: modelData; checked: true
            onToggled: editor.overlay = editor.overlay.map((x,i) => index === i ? checked : x)
        }
    }
}
