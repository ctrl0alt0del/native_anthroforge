import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: shape
    required property var values
    property bool construction: false
    signal edited(var changes)
    readonly property var bands: values.bands || []
    Layout.fillWidth: true
    spacing: Theme.gap
    function changeBand(i,key,value) {
        const rows = bands.slice()
        rows[i] = Object.assign({},rows[i],{[key]:value})
        edited({bands:rows})
    }
    Repeater {
        model: [["Size","gain",0,2,1],["Definition","definition",0,1,0],
                ["Fullness","fullness",-1,1,0],["Length","length",.5,1.5,1],["Peak bias","peak",-1,1,0]]
        StudioAmount {
            required property var modelData
            visible: !shape.construction
            objectName: "shape_" + modelData[1]
            label: modelData[0]; from: modelData[2]; to: modelData[3]
            amount: shape.values[modelData[1]] ?? modelData[4]
            onChosen: value => shape.edited({[modelData[1]]:value})
        }
    }
    RowLayout {
        visible: shape.construction || shape.bands.length > 0
        Label { text: "Regional bands"; Layout.fillWidth: true; font.weight: Font.DemiBold }
        UiButton {
            visible: shape.construction
            text: "+ Band"
            onClicked: shape.edited({bands:shape.bands.concat([{center:.5,width:.05,strength:0}])})
        }
    }
    Repeater {
        model: shape.bands.length
        ColumnLayout {
            id: band
            required property int index
            readonly property var values: shape.bands[index] || ({})
            Layout.fillWidth: true
            RowLayout {
                Label { text: "Band "+(band.index+1); color: Theme.accent; Layout.fillWidth: true }
                UiButton { visible: shape.construction; text: "Remove"; flatStyle: true; onClicked: shape.edited({bands:shape.bands.filter((v,i) => i !== band.index)}) }
            }
            StudioAmount { visible: shape.construction; label: "Centre"; amount: band.values.center ?? .5; onChosen: v => shape.changeBand(band.index,"center",v) }
            StudioAmount { visible: shape.construction; label: "Width"; amount: band.values.width ?? .05; from: .01; onChosen: v => shape.changeBand(band.index,"width",v) }
            StudioAmount { visible: !shape.construction; label: "Strength"; amount: band.values.strength ?? 0; from: -1; onChosen: v => shape.changeBand(band.index,"strength",v) }
        }
    }
    UiButton {
        visible: !shape.construction
        text: "Restore neutral"
        Layout.fillWidth: true
        onClicked: shape.edited({gain:1,definition:0,fullness:0,length:1,peak:0,
                                bands:shape.bands.map(b => Object.assign({},b,{strength:0}))})
    }
}
