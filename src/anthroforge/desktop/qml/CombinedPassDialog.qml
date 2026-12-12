import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

UiDialog {
    id: dialog
    objectName: "combinedPassDialog"
    parent: Overlay.overlay
    anchors.centerIn: parent
    title: "Choose combined Qhull pass"
    width: 380
    modal: true
    property string member: ""
    property var options: ({choices:[]})
    property string message: ""

    function choose(key, passes) {
        member = key
        options = passes
        message = ""
        if (passes.choices.length === 1) assign(passes.choices[0].id)
        else {
            target.currentIndex = Math.max(0, passes.choices.findIndex(p => p.id === passes.current))
            open()
        }
    }
    function assign(id) {
        const latest = App.skinPanel.passOptions(member)
        if (latest.reason || JSON.stringify(latest) !== JSON.stringify(options)) {
            options = latest
            message = latest.reason || "Available passes changed. Check the selection."
            target.currentIndex = -1
            open()
            return
        }
        if (id !== latest.current) App.runtime.run("guide.pass.assign", {member:member, pass_id:id})
        close()
    }
    contentItem: ColumnLayout {
        spacing: Theme.gap
        Label { text: dialog.message; visible: !!text; Layout.fillWidth: true; color: Theme.text; wrapMode: Text.Wrap }
        UiCombo {
            id: target
            objectName: "combinedPassTarget"
            Layout.fillWidth: true
            model: dialog.options.choices.map(p => p.label + "  (" + p.count + ")")
        }
        RowLayout {
            Layout.alignment: Qt.AlignRight
            UiButton { text: "Cancel"; onClicked: dialog.reject() }
            UiButton {
                objectName: "confirmCombinedPass"
                text: dialog.options.current ? "Move" : "Add"
                enabled: target.currentIndex >= 0 && !dialog.options.reason && !App.runtime.state.waiting
                onClicked: dialog.assign(dialog.options.choices[target.currentIndex].id)
            }
        }
    }
}
