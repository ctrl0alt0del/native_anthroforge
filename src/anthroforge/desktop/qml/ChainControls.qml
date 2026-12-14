import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property var editor
    readonly property var row: editor.selected
    readonly property var bones: editor.options.bones || []
    readonly property var keys: row?.members || []
    readonly property string tip: keys[keys.length-1] || ""
    readonly property var bases: editor.ancestors(tip)
    readonly property real extent: row?.depth ?? row?.axis[1]?.[2] ?? 0
    spacing: Theme.gap
    RowLayout {
        Label { text: "Chain order"; font.bold: true; color: Theme.text; Layout.fillWidth: true }
        UiButton {
            objectName: "redetectChains"
            text: "Auto-detect"
            hint: "Restore detected chains, order and fill extents"
            onClicked: panel.editor.populate(panel.editor.options.detected)
        }
        UiButton {
            objectName: "moveChainUp"
            text: "↑"
            hint: "Move chain up"
            enabled: panel.editor.pick > 0
            onClicked: panel.editor.reorder(-1)
        }
        UiButton {
            objectName: "moveChainDown"
            text: "↓"
            hint: "Move chain down"
            enabled: panel.editor.pick >= 0 && panel.editor.pick+1 < panel.editor.rows.length
            onClicked: panel.editor.reorder(1)
        }
    }
    UiScrollView {
        id: scroll
        Layout.fillWidth: true
        Layout.fillHeight: true
        Layout.minimumHeight: 54
        Column {
            width: scroll.availableWidth
            spacing: Theme.compactGap
            Repeater {
                model: panel.editor.rows.length
                UiButton {
                    required property int index
                    readonly property var chain: panel.editor.rows[index]
                    readonly property var members: chain?.members || []
                    readonly property var last: panel.editor.bones[members[members.length-1]]
                    objectName: "chainRow" + index
                    width: parent.width
                    text: (index+1) + "   " + (last?.name || "")
                    hint: (panel.editor.bones[members[0]]?.name || "") + " → " + (last?.name || "")
                    alignLeft: true
                    checked: panel.editor.pick === index
                    onClicked: panel.editor.pick = index
                }
            }
        }
    }
    RowLayout {
        UiButton {
            objectName: "addChain"
            text: "+ Add chain"
            enabled: panel.bones.some(b => !panel.editor.rows.some(r => r.members.includes(b.key)))
            onClicked: panel.editor.add()
        }
        UiButton {
            objectName: "removeChain"
            text: "Remove"
            enabled: !!panel.row
            onClicked: panel.editor.remove()
        }
    }
    GridLayout {
        columns: 2
        enabled: !!panel.row
        Label { text: "Tip"; color: Theme.muted }
        UiCombo {
            objectName: "chainTip"
            Accessible.name: "Chain tip"
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            model: panel.bones.map(b => b.name)
            currentIndex: panel.bones.findIndex(b => b.key === panel.tip)
            onActivated: index => panel.editor.changeTip(panel.bones[index].key)
        }
        Label { text: "Base"; color: Theme.muted }
        UiCombo {
            objectName: "chainBase"
            Accessible.name: "Chain base"
            Layout.fillWidth: true
            Layout.minimumWidth: 0
            model: panel.bases.map(k => panel.editor.bones[k].name)
            currentIndex: panel.bases.indexOf(panel.keys[0])
            onActivated: index => panel.editor.changePath(panel.bases.slice(index))
        }
    }
    RowLayout {
        enabled: !!panel.row
        Label { text: "Fill to"; color: Theme.text; Layout.fillWidth: true }
        UiButton {
            objectName: "chainFirstJoint"
            text: "First joint"
            checked: panel.row?.depth === null
            enabled: panel.keys.length > 1
            onClicked: panel.editor.depth(null)
        }
        UiNumberField {
            objectName: "chainDepth"
            Accessible.name: "Percentage along selected chain"
            Layout.preferredWidth: 70
            maximum: 100
            minimum: .1
            decimals: 1
            step: .1
            value: panel.extent * 100
            onEdited: value => panel.editor.depth(value / 100)
        }
        Label { text: "%"; color: Theme.muted }
    }
    Slider {
        objectName: "chainRange"
        Accessible.name: "Fill extent from base to tip"
        enabled: !!panel.row
        Layout.fillWidth: true
        from: .001
        to: 1
        stepSize: .001
        value: panel.extent
        onMoved: panel.editor.depth(value)
    }
    Label { text: "Fill between"; color: Theme.text; font.bold: true }
    UiScrollView {
        id: gaps
        Layout.fillWidth: true
        Layout.preferredHeight: Math.min(78,Math.max(32,links.implicitHeight))
        Flow {
            id: links
            width: gaps.availableWidth
            spacing: Theme.gap
            Repeater {
                model: Math.max(0,panel.editor.rows.length-1)
                UiCheck {
                    required property int index
                    objectName: "chainGap" + index
                    text: (index+1) + "–" + (index+2)
                    checked: !!panel.editor.rows[index]?.connect
                    onClicked: panel.editor.modify(index,{connect:checked})
                }
            }
        }
    }
}
