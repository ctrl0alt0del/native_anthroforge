import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: fill
    required property var editor
    property bool standalone: false
    readonly property var sources: editor.s.sources || []
    readonly property var config: editor.opts.fill
    readonly property var groups: config?.groups || []
    readonly property var links: config?.links || []
    function setField(key,value) {
        editor.field("fill",key,value)
    }
    function patch(i,changes) {
        const list = groups.slice()
        list[i] = Object.assign({},list[i],changes)
        setField("groups",list)
    }
    function addGroup() {
        editor.service.change("fill",Object.assign({},config,{
            groups:groups.concat([{sources:[]}]),links:links.concat([{enabled:true,sections:[]}])}))
    }
    function section(i,changes) {
        const updated = links.slice()
        const row = updated[i].sections[0] || {position:.5,width:1,depth:1,offset:[0,0,0]}
        updated[i] = {enabled:links[i].enabled,sections:changes ? [Object.assign({},row,changes)] : []}
        setField("links",updated)
    }
    CheckBox {
        visible: !fill.standalone
        text: "Request Fill Region"
        checked: !!fill.config
        onClicked: fill.editor.service.change("fill",checked ?
            {groups:[{sources:[]},{sources:[]}],links:[{enabled:true,sections:[]}]} : null)
    }
    Repeater {
        model: fill.groups.length
        ColumnLayout {
            id: group
            required property int index
            readonly property var row: fill.groups[index] || ({sources:[]})
            readonly property var mid: fill.links[index]?.sections?.[0]
            Layout.fillWidth: true
            Label { text: "SCP group " + (group.index+1); color: Theme.accent }
            UiCombo {
                Layout.fillWidth: true
                model: ["Add a contributor…"].concat(fill.sources.map(v => v.label))
                onActivated: i => {
                    if (i && !group.row.sources.includes(fill.sources[i-1].id))
                        fill.patch(group.index,{sources:group.row.sources.concat(fill.sources[i-1].id)})
                    currentIndex = 0
                }
            }
            Repeater {
                model: group.row.sources
                UiButton {
                    required property string modelData
                    text: (fill.sources.find(r => r.id === modelData)?.label || "Missing SCP") + "    ×"
                    Layout.fillWidth: true
                    hint: "Remove from group"
                    onClicked: fill.patch(group.index,{sources:group.row.sources.filter(k => k !== modelData)})
                }
            }
            RowLayout {
                UiCombo {
                    model: ["No cut","+X","−X","+Y","−Y","+Z","−Z"]
                    Layout.fillWidth: true
                    currentIndex: group.row.cut ? model.indexOf((group.row.cut.above ? "+" : "−")+group.row.cut.axis) : 0
                    onActivated: i => fill.patch(group.index,{cut:i ? {axis:currentText[1],above:i%2===1,at:group.row.cut?.at ?? 0} : null})
                }
                TextField {
                    visible: !!group.row.cut
                    Layout.preferredWidth: 70
                    text: group.row.cut?.at ?? 0
                    validator: DoubleValidator { bottom:-5000; top:5000; locale:"C" }
                    onEditingFinished: fill.patch(group.index,{cut:Object.assign({},group.row.cut,{at:Number(text)})})
                }
                Label { visible: !!group.row.cut; text: "mm"; color: Theme.muted }
            }
            CheckBox {
                visible: group.index < fill.links.length
                text: "Connect to next group"
                checked: !!fill.links[group.index]?.enabled
                onClicked: {
                    const list = fill.links.slice()
                    list[group.index] = Object.assign({},list[group.index],{enabled:checked})
                    fill.setField("links",list)
                }
            }
            CheckBox {
                visible: !!fill.links[group.index]?.enabled
                text: "Intermediate section"
                checked: !!group.mid
                onClicked: fill.section(group.index,checked ? {} : null)
            }
            Repeater {
                model: group.mid ? ["position","width","depth"] : []
                StudioAmount {
                    required property string modelData
                    label: modelData
                    from: modelData === "position" ? .05 : .1
                    to: modelData === "position" ? .95 : 3
                    amount: group.mid?.[modelData] ?? .5
                    onChosen: v => fill.section(group.index,{[modelData]:v})
                }
            }
        }
    }
    UiButton {
        visible: fill.groups.length > 0 && fill.groups.length < 10
        text: "+ Extend chain"
        Layout.fillWidth: true
        onClicked: fill.addGroup()
    }
}
