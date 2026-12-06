import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: link
    required property string targetId
    required property string label
    Layout.fillWidth: true
    UiButton {
        objectName: "relatedSelect_"+link.targetId; text: link.label; hint: link.label
        Layout.fillWidth: true; flatStyle: true; alignLeft: true
        enabled: !App.runtime.state.editing && !App.runtime.state.waiting
        onClicked: App.inspectionPanel.navigate(link.targetId,false)
    }
    UiButton { glyph: "frame"; hint: "Select and frame " + link.label; enabled: !App.runtime.state.editing && !App.runtime.state.waiting; onClicked: App.inspectionPanel.navigate(link.targetId,true) }
}
