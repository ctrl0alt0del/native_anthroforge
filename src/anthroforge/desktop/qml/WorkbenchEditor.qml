import QtQuick
import QtQuick.Controls
import QtQuick.Window

ApplicationWindow {
    id: modal
    required property Window workbench
    transientParent: workbench
    modality: Qt.WindowModal
    flags: Qt.Window | Qt.WindowTitleHint | Qt.WindowSystemMenuHint |
           Qt.WindowMaximizeButtonHint | Qt.WindowCloseButtonHint
    minimumWidth: 960
    minimumHeight: 620
    width: Math.max(minimumWidth, Math.min(1380, workbench.width - 84))
    height: Math.max(minimumHeight, Math.min(850, workbench.height - 76))
    x: workbench.x + Math.round((workbench.width - width) / 2)
    y: workbench.y + Math.round((workbench.height - height) / 2)
    color: Theme.background
    font.family: "Segoe UI"; font.pixelSize: 12
    palette.window: Theme.panel; palette.windowText: Theme.text; palette.text: Theme.text
    palette.buttonText: Theme.text; palette.button: Theme.header; palette.base: Theme.field
    palette.highlight: Theme.selection; palette.highlightedText: Theme.text
    palette.toolTipBase: Theme.header; palette.toolTipText: Theme.text; palette.placeholderText: Theme.muted
    palette.disabled.windowText: Theme.muted; palette.disabled.buttonText: Theme.muted

    function toggleMaximize() {
        if (visibility === Window.Maximized) showNormal()
        else showMaximized()
    }
}
