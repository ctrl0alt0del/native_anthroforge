"""Searchable shortcut details; UI adapts values without defining formula semantics."""

import re
from dataclasses import asdict
from math import degrees

from PySide6.QtCore import Property, QObject, Signal, Slot

from anthroforge.application import driving_operations, property_operations, shortcut_operations
from anthroforge.application.property_guards import driven
from anthroforge.core.numeric_properties import decode_reference
from anthroforge.core.shortcuts import Shortcut
from anthroforge.core.units import factor

from .record_model import RecordModel
from .shortcut_inspection_view import ShortcutInspectionView
from .shortcut_policy_editor import ShortcutPolicyEditor
from .values import qml


class ShortcutEditor(QObject):
    changed = Signal()

    def __init__(self, panel):
        super().__init__(panel)
        self.panel, self.key, self.state = panel, "", {}
        self.policy_editor = ShortcutPolicyEditor(self)
        self.inspection = ShortcutInspectionView(self)
        self.choices = RecordModel(self, ("key", "label", "reference", "driver"), "key")
        self.rows = RecordModel(
            self,
            ("formulaKey", "label", "expression", "inputs", "active", "status", "error"),
            "formulaKey",
        )

    @Property("QVariantMap", notify=changed)
    def details(self):
        return qml(self.state)

    @Property(QObject, constant=True)
    def targets(self):
        return self.choices

    @Property(QObject, constant=True)
    def formulas(self):
        return self.rows

    @Property(QObject, constant=True)
    def policies(self):
        return self.policy_editor

    @Property(QObject, constant=True)
    def inspectionView(self):
        return self.inspection

    @Property("QVariantMap", notify=changed)
    def fitEligibility(self):
        from anthroforge.application.skin_fit_capture import describe

        return qml(describe(self.panel.controller.session, self.key))

    @Slot("QVariantMap")
    def fit(self, settings):
        self.panel.controller.run("skin.fit", dict(shortcut=self.key, settings=settings))

    @Property("QVariantMap", notify=changed)
    def propertyValue(self):
        from .shortcut_panel import numeric_row

        value = self.selected()
        if not isinstance(value, Shortcut):
            return {}
        return qml(
            numeric_row(
                property_operations.get(self.panel.controller.session, asdict(value.reference))
            )
        )

    @Slot(int, "QVariant")
    def editProperty(self, component, value):
        self.panel.editValue(self.key, component, value, False)

    @Slot(str)
    def select(self, key):
        if key != self.key:
            self.inspection.clear()
        self.key = key
        self.synchronize()

    def selected(self):
        document = self.panel.controller.session.document
        return next((v for v in shortcut_operations.ordered(document) if v.id == self.key), None)

    def synchronize(self):
        value = self.selected()
        updated = details(value)
        if updated != self.state:
            self.state = updated
            self.changed.emit()
        elif isinstance(value, Shortcut):
            self.changed.emit()
        self.rows.synchronize_records(
            self.formula_rows(value) if updated.get("kind") == "DRIVER" else []
        )
        self.policy_editor.synchronize()
        self.inspection.synchronize()

    def formula_rows(self, value):
        session = self.panel.controller.session
        results = {r.formula: r for r in session.document.formula_results}
        return [
            formula_row(session, formula, results.get(formula.id)) for formula in value.formulas
        ]

    @Slot(str, str)
    def discover(self, search, purpose):
        session = self.panel.controller.session
        values = property_operations.discover(session, values=False)
        rows = [row for value in values for row in self.eligible_choices(session, value, purpose)]
        if purpose == "INPUT":
            rows.extend(driver_choices(session))
        self.choices.synchronize_records(match_choices(rows, search))

    def eligible_choices(self, session, value, purpose):
        if purpose == "INPUT":
            return property_choices(session, value)
        if not value["writable"]:
            return []
        rows = property_choices(session, value)
        if purpose != "LINK":
            return rows
        driver = self.selected()
        type_and_unit = (value["numeric_type"], value["dimension"])
        if not driver or (driver.numeric_type, driver.dimension) != type_and_unit:
            return []
        return [r for r in rows if not driven(session.document, decode_reference(r["reference"]))]

    @Slot("QVariantMap", result="QVariantMap")
    def linkPreview(self, reference):
        session = self.panel.controller.session
        try:
            target, current, proposed = driving_operations.direct_values(
                session, self.key, reference
            )
        except (ValueError, KeyError) as error:
            return dict(error=str(error))
        units = session.workspace.display_units
        return dict(
            differs=current != proposed, current=display_value(current, target.dimension, units),
            proposed=display_value(proposed, target.dimension, units),
            expected=[str(current), str(proposed)], reference=reference, driver=self.key,
        )

    @Slot("QVariantMap", result=bool)
    def linkProperty(self, preview):
        if self.key != preview.get("driver"):
            return False
        result = self.panel.controller.run("driver.link_property", dict(
            driver=self.key, reference=preview["reference"], expected=preview["expected"],
        ))
        self.synchronize()
        return bool(result)

    @Slot(str, "QVariant")
    def configure(self, field, value):
        current = self.selected()
        if current is None:
            return
        controller = self.panel.controller
        if isinstance(current, Shortcut):
            args = dict(
                reference=asdict(current.reference), label=str(value), exposed=current.exposed
            )
            controller.run("shortcut.expose", args)
        else:
            changes = typed_changes(current, field, value)
            controller.run("driver.configure", dict(driver=current.id, changes=changes))
        self.synchronize()

    @Slot("QVariantMap")
    def addFormula(self, reference):
        self.panel.controller.run(
            "driver.formula.add", dict(driver=self.key, target=reference, expression="value")
        )
        self.synchronize()

    @Slot(str, "QVariantMap")
    def updateFormula(self, formula, changes):
        self.panel.controller.run(
            "driver.formula.update", dict(driver=self.key, formula=formula, changes=changes)
        )
        self.synchronize()

    @Slot(str)
    def removeFormula(self, formula):
        self.panel.controller.run("driver.formula.remove", dict(driver=self.key, formula=formula))
        self.synchronize()

    @Slot(str, str, "QVariantMap", str)
    def addInput(self, formula, name, reference, driver):
        session = self.panel.controller.session
        value = driving_operations.formula_record(session, self.key, formula)
        entry = dict(name=name, property=reference) if reference else dict(name=name, driver=driver)
        self.updateFormula(formula, dict(inputs=[*(asdict(i) for i in value.inputs), entry]))

    @Slot(str, str)
    def removeInput(self, formula, name):
        value = driving_operations.formula_record(self.panel.controller.session, self.key, formula)
        self.updateFormula(
            formula, dict(inputs=[asdict(i) for i in value.inputs if i.name != name])
        )

    @Slot("QVariant")
    def setValue(self, value):
        self.panel.controller.run("driver.value", dict(driver=self.key, value=value))

    @Slot()
    def removeDriver(self):
        self.panel.controller.run("driver.remove", dict(driver=self.key))
        if self.selected() is None:
            self.select("")


def typed_changes(current, field, value):
    changes = {field: value}
    if field == "numeric_type" and value == "INTEGER" and float(current.value).is_integer():
        changes["value"] = int(current.value)
    return changes


def formula_row(session, formula, result):
    descriptor = property_operations.get(session, asdict(formula.target))
    owner = session.document.object(formula.target.target).name
    return qml(
        dict(
            formulaKey=formula.id,
            label=owner + " / " + component_label(descriptor),
            expression=formula.expression,
            inputs=[asdict(i) for i in formula.inputs],
            active=formula.enabled,
            status=result.status if result else "pending",
            error=result.error if result else "",
        )
    )


def property_choices(session, value):
    reference, rows = value["reference"], []
    count = value["components"]
    owner = session.document.object(reference["target"]).name
    for component in range(count):
        ref = dict(reference, component=component if value.get("vector", count > 1) else None)
        units = unit_label(value["dimension"], session.workspace.display_units)
        label = owner + " / " + component_label(dict(value, reference=ref))
        if units:
            label += " · " + units
        rows.append(dict(key=repr(ref), label=label, reference=ref, driver=""))
    return rows


def component_label(value):
    component = value["reference"].get("component")
    if component is None or value["components"] == 1:
        return value["label"]
    axis = "XYZ"[component] if value["components"] == 3 else str(component + 1)
    return value["label"] + " · " + axis


def match_choices(rows, search):
    query = words(search)
    def matches(row):
        tokens = words(row["label"])
        return all(any(token.startswith(term) for token in tokens) for term in query)

    found = [row for row in rows if matches(row)]
    return sorted(found, key=lambda row: (words(row["label"]) != query, row["label"].casefold()))


def words(label):
    return re.findall(r"\w+|°", label.casefold())


def unit_label(dimension, units):
    return units if dimension == "LENGTH" else "°" if dimension == "ANGLE" else ""


def display_value(value, dimension, units):
    displayed = value / factor(units) if dimension == "LENGTH" else value
    if dimension == "ANGLE":
        displayed = degrees(value)
    text = str(displayed) if isinstance(displayed, int) else f"{displayed:.8g}"
    return (text + " " + unit_label(dimension, units)).rstrip()


def details(value):
    if value is None:
        return {}
    return dict(
        asdict(value),
        kind="PROPERTY" if isinstance(value, Shortcut) else "DRIVER",
        id=value.id,
        valueText=str(value.value) if hasattr(value, "value") else "",
    )


def driver_choices(session):
    return [
        dict(key=d.id, label=d.label + " · Driver", reference={}, driver=d.id)
        for d in session.document.driving_shortcuts
    ]
