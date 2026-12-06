import QtQuick.Layouts

ColumnLayout {
    id: dimensions
    required property var editorPanel
    Layout.fillWidth: true; spacing: Theme.gap
    NumericSetting { propertyReference: ({target:dimensions.editorPanel.item.id,path:["primitive","pieces","@"+dimensions.editorPanel.piece.id,"width"]}); length: true; label: "Width"; value: dimensions.editorPanel.piece.width || .1; onEdited: value => dimensions.editorPanel.pieceSetting("width",value) }
    NumericSetting { propertyReference: ({target:dimensions.editorPanel.item.id,path:["primitive","pieces","@"+dimensions.editorPanel.piece.id,"depth"]}); length: true; label: "Depth"; value: dimensions.editorPanel.piece.depth || .1; onEdited: value => dimensions.editorPanel.pieceSetting("depth",value) }
}
