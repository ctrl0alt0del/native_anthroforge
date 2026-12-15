import AnthroForge.Desktop 1.0
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: panel
    required property var guides
    readonly property var groups: guides.orphans || []
    readonly property var review: guides.review || ({})
    readonly property bool reviewing: !!review.token
    readonly property var destination: (guides.checkpoints || []).find(c => c.id === guides.active)
    property var checked: []
    property var adjustments: ({})
    onReviewChanged: {
        checked = []
        adjustments = ({})
    }
    function corrections() {
        const values = {}
        for (const group of review.groups)
            Object.assign(values, group.landmarks)
        return Object.assign(values, adjustments)
    }
    function adjust(key, points, index, value) {
        const source = (adjustments[key] || points).slice()
        source[index] = value
        adjustments = Object.assign({}, adjustments, {[key]: source})
    }
    Layout.fillWidth: true
    visible: groups.length > 0
    Label {
        Layout.fillWidth: true; wrapMode: Text.Wrap; color: Theme.accent
        text: panel.reviewing ? "Review projection onto " + panel.destination?.label
                : "Detached work · choose a checkpoint and select groups to repair."
    }
    Repeater {
        model: panel.reviewing ? panel.review.groups : panel.groups
        ColumnLayout {
            id: group
            required property var modelData
            Layout.fillWidth: true
            CheckBox {
                id: choice
                enabled: !modelData.error
                Layout.fillWidth: true
                contentItem: Label {
                    leftPadding: choice.indicator.width + 6; color: Theme.text
                    text: modelData.names.join(", "); wrapMode: Text.Wrap
                }
                onToggled: panel.checked = checked ? panel.checked.concat([modelData.id])
                                              : panel.checked.filter(k => k !== modelData.id)
            }
            Label {
                Layout.fillWidth: true; wrapMode: Text.Wrap
                visible: !!modelData.error; color: Theme.accent
                text: modelData.error || ""
            }
            Repeater {
                model: Object.keys(group.modelData.landmarks || ({}))
                ColumnLayout {
                    id: source
                    required property string modelData
                    readonly property var points: group.modelData.landmarks[modelData]
                    Layout.fillWidth: true
                    Label {
                        color: Theme.muted
                        text: group.modelData.names[group.modelData.objects.indexOf(source.modelData)]
                    }
                    Repeater {
                        model: source.points
                        UiField {
                            required property var modelData
                            required property int index
                            Layout.fillWidth: true
                            text: modelData.map(v => Number(v).toPrecision(7)).join(", ")
                            Accessible.name: "World coordinates for landmark " + (index + 1)
                            onTextEdited: panel.adjust(source.modelData, source.points, index,
                                                       text.split(",").map(v => Number(v.trim())))
                        }
                    }
                }
            }
        }
    }
    UiButton {
        visible: panel.reviewing && Object.keys(panel.adjustments).length > 0
        text: "Update projection"
        onClicked: App.runtime.run("guide.orphan.preview", {
            targets: panel.review.groups.map(g => g.id),
            checkpoint: panel.review.checkpoint, corrections: panel.corrections()
        })
    }
    RowLayout {
        UiButton {
            enabled: !!panel.destination?.assignable && panel.checked.length > 0 && !Object.keys(panel.adjustments).length
            text: panel.reviewing ? "Confirm selected" : "Preview projection"
            onClicked: {
                if (panel.reviewing)
                    App.runtime.run("guide.orphan.commit", {token: panel.review.token, approved: panel.checked})
                else
                    App.runtime.run("guide.orphan.preview", {targets: panel.checked, checkpoint: panel.destination.id})
            }
        }
        UiButton {
            visible: panel.reviewing; text: "Cancel"
            onClicked: App.runtime.run("guide.orphan.cancel", {})
        }
    }
}
