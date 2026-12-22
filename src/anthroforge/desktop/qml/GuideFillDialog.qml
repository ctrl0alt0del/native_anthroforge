import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiDialog {
    id: dialog
    objectName: "guideFillDialog"
    parent: Overlay.overlay
    anchors.centerIn: parent
    modal: true
    focus: true
    title: "Fill Region  ·  Drawing support"
    width: Math.min(480, parent.width - 2 * Theme.inset)
    height: Math.min(650, parent.height - 2 * Theme.inset)
    property string checkpoint: ""
    property var opts: ({})
    property var s: ({})
    property string token: ""
    property var review: ({})
    readonly property bool ready: !!token && review.token === token && !!review.valid
    readonly property var service: dialog
    function begin(id) {
        checkpoint = id
        s = {sources:App.meshFit.studio.contributors(id)}
        change("fill",{groups:[{sources:[]},{sources:[]}],links:[{enabled:true,sections:[]}]})
        open()
    }
    function change(key,value) {
        opts = {[key]:value}
        token = ""
        review = {}
    }
    function field(key,name,value) {
        change(key,Object.assign({},opts[key],{[name]:value}))
    }
    onClosed: App.runtime.run("studio.close",{})
    Timer {
        interval: 180
        running: dialog.visible && !!dialog.token && !!dialog.review.busy
        repeat: true
        onTriggered: dialog.review = App.meshFit.studio.fillStatus()
    }
    contentItem: ColumnLayout {
        UiScrollView {
            id: scroll
            Layout.fillWidth: true
            Layout.fillHeight: true
            contentWidth: availableWidth
            StudioFill {
                editor: dialog
                standalone: true
                enabled: !dialog.review.busy
                width: scroll.availableWidth
            }
        }
        Label {
            Layout.fillWidth: true
            wrapMode: Text.Wrap
            text: dialog.review.error || (dialog.review.busy ? "Checking support…" :
                  dialog.ready ? "Support checked. Recovered groups  " + dialog.review.recovered.length :
                  "Choose existing skeletal contributors in order.")
        }
        RowLayout {
            Item { Layout.fillWidth: true }
            UiButton { text: "Cancel"; onClicked: dialog.reject() }
            UiButton {
                enabled: !dialog.review.busy
                primary: true
                text: dialog.ready ? "Use for drawing" : "Check support"
                onClicked: {
                    if (dialog.ready) {
                        if (App.runtime.run("guide.fill.accept",{token:dialog.token})) dialog.accept()
                        return
                    }
                    dialog.token = App.runtime.run("guide.fill.preview",{
                        checkpoint:dialog.checkpoint,config:dialog.opts.fill}) || ""
                    dialog.review = App.meshFit.studio.fillStatus()
                }
            }
        }
    }
}
