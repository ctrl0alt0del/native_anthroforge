import QtQuick
import QtQuick.Controls

ScrollView {
    id: control
    property real paneInset: 0
    clip: true
    contentWidth: availableWidth
    // Reserve the gutter even when content fits; calculation feedback cannot narrow fields.
    leftPadding: paneInset
    rightPadding: Math.max(paneInset, ScrollBar.vertical.implicitWidth + Theme.compactGap)
    ScrollBar.vertical.policy: control.contentHeight > control.availableHeight ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff
}
