import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Button {
    id: control
    property string glyph: ""
    property string hint: ""
    property int glyphSize: display === AbstractButton.IconOnly ? 20 : 16
    property bool primary: false
    property bool flatStyle: false
    property bool alignLeft: false
    implicitHeight: Theme.controlHeight
    implicitWidth: Math.max(28, contentItem.implicitWidth + 18)
    // Compact callers keep the same content size; padding yields before content clips.
    horizontalPadding: Math.min(Theme.gap, Math.max(0, (width - Math.min(implicitContentWidth, implicitContentHeight)) / 2))
    verticalPadding: Math.min(6, Math.max(0, (height - implicitContentHeight) / 2))
    hoverEnabled: true
    font.pixelSize: 12
    font.weight: primary || checked ? Font.DemiBold : Font.Normal
    Accessible.name: hint || text
    ToolTip.visible: hovered && (!!hint || label.truncated)
    ToolTip.text: label.truncated ? text + (hint ? "\n" + hint : "") : hint
    ToolTip.delay: 500
    contentItem: Item {
        // Layout rounds child widths to pixels; reserve the full text advance first.
        implicitWidth: (icon.visible ? icon.sourceSize.width : 0) + (label.visible ? Math.ceil(label.implicitWidth) : 0) + (icon.visible && label.visible ? 6 : 0)
        implicitHeight: Math.max(icon.visible ? icon.sourceSize.height : 0, label.visible ? label.implicitHeight : 0)
        RowLayout {
            width: Math.min(parent.width, parent.implicitWidth); height: parent.height
            x: control.alignLeft ? 0 : (parent.width - width) / 2
            spacing: 6
            Image {
                id: icon
                visible: !!control.glyph
                source: control.glyph ? "icons/" + control.glyph + ".svg" : ""
                sourceSize: Qt.size(control.glyphSize,control.glyphSize)
                Layout.preferredWidth: sourceSize.width; Layout.preferredHeight: sourceSize.height
                opacity: control.enabled ? 1 : .35
            }
            Text {
                id: label
                visible: control.display !== AbstractButton.IconOnly && !!control.text; text: control.text; font: control.font
                color: !control.enabled ? Theme.muted : control.primary ? Theme.accentInk
                    : control.checked ? Theme.accent : Theme.text
                horizontalAlignment: control.alignLeft ? Text.AlignLeft : Text.AlignHCenter
                verticalAlignment: Text.AlignVCenter
                Layout.fillWidth: true; Layout.minimumWidth: 0
                elide: Text.ElideRight
            }
        }
    }
    background: Rectangle {
        // The shared SVG icons have light strokes and need a dark surface.
        readonly property bool primaryIcon: control.primary && control.enabled && control.display === AbstractButton.IconOnly
        radius: Theme.radius
        color: {
            if (primaryIcon) return control.hovered || control.down ? Theme.hover : Theme.selection;
            if (control.primary && control.enabled)
                return control.hovered || control.down ? Theme.accentHover : Theme.accent;
            if (control.checked || control.down) return Theme.selection;
            if (control.hovered && control.enabled) return Theme.hover;
            return control.flatStyle ? "transparent" : Theme.header;
        }
        border.color: {
            if (primaryIcon) return control.visualFocus ? Theme.focus : Theme.accent;
            if (control.visualFocus) return control.primary && control.enabled ? Theme.accentInk : Theme.focus;
            if (control.primary && control.enabled) return "transparent";
            if (control.checked) return Theme.selectionBorder;
            return control.flatStyle ? "transparent" : Theme.border;
        }
        border.width: control.visualFocus ? 2 : 1
        opacity: control.enabled ? 1 : .62
    }
}
