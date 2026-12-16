import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    property var propertyBase: ({})
    function propertyRef(name,component) { return propertyBase.target ? {target:propertyBase.target,path:propertyBase.path.concat([name]),component:component===undefined?null:component} : ({}); }
    required property var profile
    property bool longitudinal: false
    property bool previewing: false
    property var scaleBasis: null
    readonly property real depth: Math.max(0,...(profile.depths || []))
    signal edited(var profile)
    signal resetRequested()
    Layout.fillWidth: true; spacing: Theme.gap
    function profileValues() {
        return {depths: Array.from(profile.depths), peaks: Array.from(profile.peaks),
                roundness: profile.roundness, direction: profile.direction, initialized: profile.initialized}
    }
    function change(key,value) { const next=profileValues(); next[key]=value; edited(next); }
    function station(key,index,value) { const values=Array.from(profile[key]); values[index]=value; change(key,values); }
    function scale(value) {
        const basis=scaleBasis || profileValues();
        const maximum=Math.max(...basis.depths);
        if(maximum<=0) return;
        const next=App.runtime.run("tissue.profile.scaled",{profile:basis,factor:value/maximum});
        if(next) edited(next);
    }
    NumericSetting {
        objectName: "tissueProfileDepth"; label: "Overall depth"; length: true
        minimum: 0; maximum: 10; value: panel.depth; live: !panel.previewing
        enabled: panel.depth>0 || panel.scaleBasis!==null
        hint: "Scale all four station depths proportionally. For an all-zero profile, set a station depth or reset first."
        onScrubbingChanged: panel.scaleBasis=scrubbing ? App.runtime.run("tissue.profile.scaled",{profile:panel.profileValues(),factor:1}) : null
        onEdited: value=>panel.scale(value)
    }
    UiSection {
        title: "Profile stations"; expanded: false
        ProfilePlot {
            readonly property var points: (panel.profile.depths || []).reduce((all, d, i) => all.concat([i, d]), [])
            samples: points; knots: points; Accessible.name: "Depth at the four profile stations"
        }
        GridLayout {
            columns: panel.longitudinal ? 2 : 3; Layout.fillWidth: true
            Label { text: "Station"; color: Theme.muted }
            Label { text: "Depth · " + App.runtime.state.display_units; color: Theme.muted; Layout.fillWidth: true }
            Label { visible: !panel.longitudinal; text: "Peak"; color: Theme.muted; Layout.fillWidth: true }
            Repeater {
                model: 4
                RowLayout {
                    id: row
                    required property int index
                    Layout.columnSpan: panel.longitudinal ? 2 : 3; Layout.fillWidth: true
                    Label { text: row.index + 1; Layout.preferredWidth: 40; color: Theme.text }
                    UiNumberField {
                        readonly property real unitFactor: App.runtime.state.unit_factor
                        propertyReference: panel.propertyRef("depths",row.index)
                        Accessible.name: "Station " + (row.index+1) + " depth"
                        objectName: "numericStation " + (row.index+1) + " · depth"
                        Layout.fillWidth: true; Layout.preferredWidth: 70
                        value: (panel.profile.depths?.[row.index] || 0) / unitFactor
                        minimum: 0; maximum: 10 / unitFactor
                        onEdited: value => panel.station("depths",row.index,value * unitFactor)
                    }
                    UiNumberField {
                        visible: !panel.longitudinal
                        propertyReference: panel.propertyRef("peaks",row.index)
                        Accessible.name: "Station " + (row.index+1) + " peak"
                        objectName: "numericStation " + (row.index+1) + " · peak"
                        Layout.fillWidth: true; Layout.preferredWidth: 70
                        value: panel.profile.peaks?.[row.index] ?? 0.5; minimum: 0.1; maximum: 0.9
                        onEdited: value => panel.station("peaks",row.index,value)
                    }
                }
            }
        }
    }
    UiCombo { visible: !panel.longitudinal; enumLabels:true; objectName: "tissueProfileDirection"; Layout.fillWidth: true; model: ["LOCAL","SMOOTH","SECTION"]; currentIndex: Math.max(0,model.indexOf(panel.profile.direction)); onActivated: panel.change("direction",currentText) }
    NumericSetting { visible: !panel.longitudinal; propertyReference: panel.propertyRef("roundness"); label: "Roundness"; value: panel.profile.roundness ?? 1; onEdited: value=>panel.change("roundness",value) }
    UiButton { objectName: "tissueProfileReset"; text: panel.longitudinal ? "Reset profile" : "Reset profile from amount"; Layout.fillWidth: true; onClicked: panel.resetRequested() }
}
