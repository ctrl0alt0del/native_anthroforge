import QtQuick

UiCombo {
    id: control
    property var codes: []
    property string value: ""
    signal chosen(string code)
    model: codes; enumLabels:true
    function selectedIndex() { return Math.max(0, control.codes.indexOf(control.value)) }
    currentIndex: selectedIndex()
    onActivated: index => {
        chosen(codes[index])
        if (currentIndex !== selectedIndex()) currentIndex = Qt.binding(selectedIndex)
    }
}
