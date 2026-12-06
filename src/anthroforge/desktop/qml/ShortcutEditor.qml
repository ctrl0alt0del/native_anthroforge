import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ScrollView {
    id: editor
    required property var adapter
    property var details: adapter.details
    signal inspectRequested()
    property string purpose: ""
    property string inputFormula: ""
    property string targetFormula: ""
    property var pendingLink: ({})
    property string targetError: ""
    property string selectedFormula: ""
    property string editingKey: ""
    onDetailsChanged: if ((details.id || "") !== editingKey) {
        editingKey = details.id || ""
        selectedFormula = ""
        purpose = ""
        targetError = ""
    }
    function openPicker(kind) {
        purpose = kind
        targetError = ""
        filter.clear()
        adapter.discover("", purpose)
        picker.currentIndex = picker.count ? 0 : -1
        filter.forceActiveFocus()
    }
    function chooseTarget(label, reference, driver) {
        if (purpose === "LINK") { chooseLink(label, reference); return }
        if (purpose === "INPUT") adapter.addInput(inputFormula, alias.text, reference, driver)
        else if (targetFormula) adapter.updateFormula(targetFormula, {target: reference})
        else adapter.addFormula(reference)
        purpose = ""
    }
    function chooseLink(label, reference) {
        const preview = adapter.linkPreview(reference)
        if (preview.error) { targetError = preview.error; return }
        if (preview.differs) {
            pendingLink = preview
            confirmLink.targetLabel = label
            confirmLink.open()
        } else if (adapter.linkProperty(preview)) purpose = ""
    }
    UiDialog {
        id: confirmLink
        title: "Add shortcut target"; modal: true
        property string targetLabel: ""
        standardButtons: Dialog.Ok | Dialog.Cancel
        onAccepted: if (editor.adapter.linkProperty(editor.pendingLink)) editor.purpose = ""
        Label {
            text: confirmLink.targetLabel + "\n" + editor.pendingLink.current + " → " + editor.pendingLink.proposed
            color: Theme.text; wrapMode: Text.WordWrap; width: Math.min(360, implicitWidth)
        }
    }
    clip: true
    ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
    SkinFitDialog { id: fitting; adapter: editor.adapter }
    ColumnLayout {
    width: editor.availableWidth
    spacing: Theme.inset
    RowLayout {
        Layout.fillWidth: true
        UiButton { text: "‹"; hint: "Back to shortcuts"; onClicked: { editor.purpose=""; editor.adapter.select(""); } }
        UiField { objectName: "shortcutLabel"; text: editor.details.label || ""; placeholderText: "Shortcut label"; Layout.fillWidth: true; onEditingFinished: editor.adapter.configure("label",text) }
    }
    RowLayout {
        visible: editor.details.kind === "DRIVER" && advanced.expanded; Layout.fillWidth: true
        UiCombo {
            model: ["REAL","INTEGER"]; Layout.fillWidth: true
            currentIndex: model.indexOf(editor.details.numeric_type)
            hint: "Virtual input numerical type"
            onActivated: editor.adapter.configure("numeric_type",currentText)
        }
        UiCombo {
            model: ["SCALAR","LENGTH","ANGLE"]; Layout.fillWidth: true
            currentIndex: model.indexOf(editor.details.dimension)
            hint: "Canonical quantity: dimensionless, metres, or radians"
            onActivated: editor.adapter.configure("dimension",currentText)
        }
    }
    RowLayout {
        visible: editor.details.kind === "DRIVER"; Layout.fillWidth: true
        Label { text: "Value" + (driverValue.unitLabel ? " · "+driverValue.unitLabel : ""); color: Theme.text }
        UiQuantityField {
            id: driverValue; objectName: "driverValue"
            Layout.fillWidth: true; canonicalValue: editor.details.valueText || "0"
            numericType: editor.details.numeric_type || "REAL"; dimension: editor.details.dimension || "SCALAR"
            onCanonicalEdited: value => editor.adapter.setValue(value)
        }
    }
    RowLayout {
        visible: editor.details.kind === "DRIVER"; Layout.fillWidth: true
        Label { text: "Targets"; color: Theme.text; Layout.fillWidth: true }
        UiButton { objectName: "addShortcutTarget"; text: "Add target"; onClicked: editor.openPicker("LINK") }
    }
    Repeater {
        model: editor.details.kind === "DRIVER" && !advanced.expanded ? editor.adapter.formulas : null
        Label {
            required property string label
            required property string status
            required property string error
            Layout.fillWidth: true; color: Theme.muted; wrapMode: Text.WordWrap
            text: label + (status === "pending" ? " · Pending" : status === "failed" ? " · " + (error || "Failed") : "")
        }
    }
    UiSection {
        id: advanced
        title: "Formulas & update settings"; expanded: false
        visible: editor.details.kind === "DRIVER"
        UiButton { text: "Add formula"; onClicked: { editor.targetFormula = ""; editor.openPicker("TARGET") } }
        ShortcutPolicies { Layout.fillWidth: true; adapter: editor.adapter.policies }
    }
    UiButton {
        objectName: "shortcutFitBones"; text: editor.adapter.fitEligibility.warnings?.length ? "⚠ Fit to bones…" : "Fit to bones…"; Layout.fillWidth: true
        enabled: editor.adapter.fitEligibility.available
        hint: editor.adapter.fitEligibility.reason || (editor.adapter.fitEligibility.warnings || []).join("\n") || "Create a bone-driven skin for this shortcut's range."
        onClicked: fitting.initialize()
    }
    ShortcutPropertyValue { visible: editor.details.kind === "PROPERTY"; adapter: editor.adapter; details: editor.details; Layout.fillWidth: true }
    UiButton { text: "Inspect shortcut"; Layout.fillWidth: true; onClicked: editor.inspectRequested() }
    UiButton { visible: editor.details.kind === "DRIVER"; text: "Delete driver"; hint: "Remove this driver and its formulas; retain current target values"; onClicked: editor.adapter.removeDriver() }
    ColumnLayout {
        visible: !!editor.purpose; Layout.fillWidth: true
        RowLayout {
            UiField {
                id: filter; objectName: "shortcutTargetSearch"; Layout.fillWidth: true; placeholderText: "Search objects and properties"
                onTextChanged: if (editor.purpose) {
                    editor.targetError = ""
                    editor.adapter.discover(text, editor.purpose)
                    picker.currentIndex = picker.count ? 0 : -1
                }
                Keys.onUpPressed: picker.decrementCurrentIndex()
                Keys.onDownPressed: picker.incrementCurrentIndex()
                onAccepted: if (picker.currentItem) picker.currentItem.choose()
                Keys.onEscapePressed: event => { editor.purpose = ""; event.accepted = true }
            }
            UiButton { text: "×"; hint: "Close property picker"; onClicked: editor.purpose="" }
        }
        UiField { id: alias; visible: editor.purpose==="INPUT"; Layout.fillWidth: true; placeholderText: "Input name used in expression"; text: "input" }
        Label {
            visible: !!editor.targetError || picker.count === 0
            Layout.fillWidth: true; color: Theme.muted; wrapMode: Text.WordWrap
            text: editor.targetError || "No matching properties."
        }
        ListView {
            id: picker; objectName: "formulaPropertyPicker"; Layout.fillWidth: true; Layout.preferredHeight: 170
            model: editor.adapter.targets; clip: true; ScrollBar.vertical: ScrollBar {}
            delegate: ItemDelegate {
                required property string key
                required property string label
                required property var reference
                required property string driver
                property string pressedKey: ""
                width: ListView.view.width; height: Math.max(32, choice.implicitHeight + 10)
                highlighted: ListView.isCurrentItem
                contentItem: Label { id: choice; text: label; color: Theme.text; wrapMode: Text.Wrap; font.pixelSize: 11 }
                background: Rectangle { color: parent.highlighted ? Theme.selection : parent.hovered ? Theme.hover : "transparent" }
                function choose() { editor.chooseTarget(label, reference, driver) }
                onPressed: pressedKey = key
                onClicked: if (pressedKey === key) choose()
                onCanceled: pressedKey = ""
            }
        }
    }
    ListView {
        objectName: "drivingFormulaList"; Layout.fillWidth: true; Layout.preferredHeight: 300
        visible: editor.details.kind === "DRIVER" && advanced.expanded; model: editor.adapter.formulas
        clip: true; spacing: Theme.inset; ScrollBar.vertical: ScrollBar {}
        delegate: ColumnLayout {
            id: formula
            required property string formulaKey
            required property string label
            required property string expression
            required property var inputs
            required property bool active
            required property string status
            required property string error
            readonly property bool editing: editor.selectedFormula === formulaKey
            width: ListView.view.width; spacing: 4
            RowLayout {
                Layout.fillWidth: true
                UiCheck { Accessible.name: "Enable formula for " + formula.label; checked: formula.active; onClicked: editor.adapter.updateFormula(formula.formulaKey,{enabled:checked}) }
                UiButton {
                    text: formula.label; hint: "Edit formula for " + formula.label; checked: formula.editing
                    flatStyle: true; alignLeft: true; Layout.fillWidth: true
                    onClicked: editor.selectedFormula = formula.editing ? "" : formula.formulaKey
                }
                UiButton { visible: formula.editing; text: "×"; hint: "Remove formula; keep current value"; onClicked: editor.adapter.removeFormula(formula.formulaKey) }
            }
            UiButton {
                visible: formula.editing; text: "Change target…"; flatStyle: true
                onClicked: { editor.targetFormula = formula.formulaKey; editor.openPicker("TARGET") }
            }
            Label {
                visible: formula.status === "failed" || formula.status === "pending"
                text: formula.error || formula.status; color: formula.status === "failed" ? Theme.danger : Theme.muted
                Layout.fillWidth: true; wrapMode: Text.Wrap
            }
            RowLayout {
                visible: formula.editing; Layout.fillWidth: true
                UiField { Layout.fillWidth: true; text: formula.expression; placeholderText: "value * 2"; onEditingFinished: editor.adapter.updateFormula(formula.formulaKey,{expression:text}) }
                UiButton { text: formula.status === "failed" ? "!" : formula.status === "pending" ? "◷" : "✓"; hint: formula.error || formula.status; flatStyle: true; Layout.preferredWidth: 30 }
            }
            RowLayout {
                Layout.fillWidth: true
                visible: formula.editing
                Label { text: "value = this driver's input"; color: Theme.muted; font.pixelSize: 10; Layout.fillWidth: true; wrapMode: Text.Wrap }
                UiButton { text: "+ Input"; onClicked: { editor.inputFormula = formula.formulaKey; editor.openPicker("INPUT") } }
            }
            ListView {
                visible: formula.editing && count>0; Layout.fillWidth: true; Layout.preferredHeight: Math.min(120,count*30)
                model: formula.inputs; clip: true; ScrollBar.vertical: ScrollBar {}
                delegate: RowLayout {
                    required property var modelData
                    width: ListView.view.width; height: 30
                    Label { text: modelData.name; color: Theme.text; Layout.fillWidth: true }
                    UiButton { text: "×"; hint: "Remove input"; onClicked: editor.adapter.removeInput(formula.formulaKey,modelData.name) }
                }
            }
        }
    }
    }
}
