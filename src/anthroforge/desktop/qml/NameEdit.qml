import QtQuick

UiField {
    id: field
    required property string targetId
    required property string modelName
    property string editTarget: ""
    property string originalName: ""
    signal renameRequested(string target, string name)

    function finishEdit() {
        const target = editTarget, name = text.trim(), original = originalName
        editTarget = ""
        if (target && name && name !== original) renameRequested(target, name)
        if (!editTarget) text = modelName
    }
    function cancelEdit() {
        editTarget = ""
        text = modelName
        focus = false
    }
    onActiveFocusChanged: {
        if (activeFocus) {
            text = modelName
            editTarget = targetId
            originalName = modelName
        } else finishEdit()
    }
    onModelNameChanged: if (!editTarget) text = modelName
    onTargetIdChanged: if (editTarget && targetId !== editTarget) {
        finishEdit()
        focus = false
    }
    onAccepted: { finishEdit(); focus = false }
    Component.onCompleted: text = modelName
}
