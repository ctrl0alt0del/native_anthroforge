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
        if (topics) topics.index = 0
    }
    function targetCaption(label) {
        const parts = label.split(" / ")
        if (parts.length < 3) return label
        return parts.slice(-2).join(" · ") + " · " + parts[0]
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
        ToolIcon { glyph: "undo"; text: "Back to model controls"; onClicked: { editor.purpose = ""; editor.adapter.select("") } }
        UiField { objectName: "shortcutLabel"; text: editor.details.label || ""; placeholderText: "Shortcut label"; Layout.fillWidth: true; Layout.minimumWidth: 0; onEditingFinished: { if (text !== editor.details.label) editor.adapter.configure("label", text) } }
        ToolIcon { glyph: "inspect"; text: "Inspect shortcut"; onClicked: editor.inspectRequested() }
    }
    ShortcutPages {
        id: topics; objectName: "shortcutTopics"; Accessible.name: "Shortcut settings"
        visible: !editor.purpose
        onCurrentChanged: if (editor.contentItem) editor.contentItem.contentY = 0
        topics: editor.details.kind === "DRIVER" ? ["Value", "Attachment policy", "Formulas"] : ["Value", "Attachment policy"]
    }
    ShortcutPropertyValue { visible: !editor.purpose && topics.current === "Value" && editor.details.kind === "PROPERTY"; adapter: editor.adapter; details: editor.details; Layout.fillWidth: true }
    Loader {
        id: policyPage; active: topics.current === "Attachment policy"
        visible: active && !editor.purpose; Layout.fillWidth: true
        sourceComponent: ShortcutPolicies { adapter: editor.adapter.policies }
    }
    UiSection {
        title: "Value type and units"; expanded: false
        visible: !editor.purpose && editor.details.kind === "DRIVER" && topics.current === "Formulas"
        RowLayout {
            Layout.fillWidth: true
            UiCombo {
                enumLabels: true; model: ["REAL","INTEGER"]; Layout.fillWidth: true
                currentIndex: model.indexOf(editor.details.numeric_type)
                hint: "Virtual input numerical type"
                onActivated: editor.adapter.configure("numeric_type",currentText)
            }
            UiCombo {
                enumLabels: true; model: ["SCALAR","LENGTH","ANGLE"]; Layout.fillWidth: true
                currentIndex: model.indexOf(editor.details.dimension)
                hint: "Canonical quantity: dimensionless, metres, or radians"
                onActivated: editor.adapter.configure("dimension",currentText)
            }
        }
    }
    RowLayout {
        visible: !editor.purpose && editor.details.kind === "DRIVER" && topics.current === "Value"; Layout.fillWidth: true
        Label { text: "Value" + (driverValue.unitLabel ? " · "+driverValue.unitLabel : ""); color: Theme.text }
        UiQuantityField {
            id: driverValue; objectName: "driverValue"
            Layout.fillWidth: true; canonicalValue: editor.details.valueText || "0"
            numericType: editor.details.numeric_type || "REAL"; dimension: editor.details.dimension || "SCALAR"
            onCanonicalEdited: value => editor.adapter.setValue(value)
        }
    }
    RowLayout {
        visible: !editor.purpose && editor.details.kind === "DRIVER" && topics.current === "Value"; Layout.fillWidth: true
        Label { text: "Targets"; color: Theme.text; Layout.fillWidth: true }
        UiButton { objectName: "addShortcutTarget"; text: "Add target"; onClicked: editor.openPicker("LINK") }
    }
    ListView {
        visible: !editor.purpose && topics.current === "Value" && editor.details.kind === "DRIVER" && count > 0
        model: editor.details.kind === "DRIVER" ? editor.adapter.formulas : null
        Layout.fillWidth: true; Layout.preferredHeight: Math.min(104, contentHeight)
        clip: true; ScrollBar.vertical: ScrollBar {}
        delegate: UiButton {
            required property string formulaKey
            required property string label
            required property string status
            required property string error
            width: ListView.view.width - Theme.inset
            alignLeft: true; flatStyle: true; glyph: "target"
            text: editor.targetCaption(label) + (status === "pending" ? " · Pending" : status === "failed" ? " · Failed" : "")
            hint: error || label
            onClicked: { editor.selectedFormula = formulaKey; topics.index = 2 }
        }
    }
    UiButton {
        visible: !editor.purpose && topics.current === "Formulas"; text: "Add formula"; glyph: "plus"
        onClicked: { editor.targetFormula = ""; editor.openPicker("TARGET") }
    }
    RowLayout {
        visible: !editor.purpose && topics.current === "Value"; Layout.fillWidth: true
        UiButton {
            objectName: "shortcutFitBones"; text: editor.adapter.fitEligibility.warnings?.length ? "⚠ Fit to bones…" : "Fit to bones…"
            enabled: editor.adapter.fitEligibility.available; flatStyle: true; glyph: "mesh"
            hint: editor.adapter.fitEligibility.reason || (editor.adapter.fitEligibility.warnings || []).join("\n") || "Create a bone-driven skin for this shortcut’s range."
            onClicked: fitting.initialize()
        }
        Item { Layout.fillWidth: true }
        ToolIcon { visible: editor.details.kind === "DRIVER"; glyph: "delete"; text: "Delete driver"; hint: "Remove the driver and its formulas; retain current target values"; onClicked: editor.adapter.removeDriver() }
    }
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
        objectName: "drivingFormulaList"; Layout.fillWidth: true; Layout.preferredHeight: Math.min(330, contentHeight)
        visible: !editor.purpose && editor.details.kind === "DRIVER" && topics.current === "Formulas"; model: editor.adapter.formulas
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
                    objectName: "formulaTarget_" + formula.formulaKey
                    text: editor.targetCaption(formula.label); hint: formula.label; checked: formula.editing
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
