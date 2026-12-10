"""Portable shortcut definitions; no compiled expression handles enter documents."""

from typing import Any

from anthroforge.core.entities import attachment_from
from anthroforge.core.numeric_properties import decode_reference
from anthroforge.core.results import ReadRevision
from anthroforge.core.shortcut_edits import OverrideBinding, ShortcutEdit
from anthroforge.core.shortcuts import (
    DrivingFormula,
    DrivingShortcut,
    FormulaInput,
    FormulaResult,
    Shortcut,
)


def shortcut(value: dict[str, Any]) -> Shortcut:
    return Shortcut(
        decode_reference(value["reference"]),
        value.get("label", ""),
        value.get("exposed", False),
    )


def formula_input(value: dict[str, Any]) -> FormulaInput:
    reference = decode_reference(value["property"]) if value.get("property") else None
    return FormulaInput(value["name"], reference, value.get("driver", ""))


def formula(value: dict[str, Any]) -> DrivingFormula:
    data = dict(value, target=decode_reference(value["target"]))
    data["inputs"] = tuple(formula_input(v) for v in value.get("inputs", ()))
    return DrivingFormula(**data)


def driver(value: dict[str, Any]) -> DrivingShortcut:
    data = {k: v for k, v in value.items() if k != "policy"}  # Attachment policies left in 0.5.2.
    data["formulas"] = tuple(formula(v) for v in value.get("formulas", ()))
    return DrivingShortcut(**data)


def result(value: dict[str, Any]) -> FormulaResult:
    data = dict(
        value,
        inputs=tuple(
            ReadRevision(**dict(v, membership=tuple(v.get("membership", ()))))
            for v in value.get("inputs", ())
        ),
    )
    data["pending"] = tuple(value.get("pending", ()))
    if isinstance(data.get("value"), list):
        data["value"] = tuple(data["value"])
    return FormulaResult(**data)


def document_fields(value: dict[str, Any]) -> dict[str, Any]:
    return {
        "shortcuts": tuple(shortcut(v) for v in value.get("shortcuts", ())),
        "driving_shortcuts": tuple(driver(v) for v in value.get("driving_shortcuts", ())),
        "formula_results": tuple(result(v) for v in value.get("formula_results", ())),
        "shortcut_order": tuple(value.get("shortcut_order", ())),
        "shortcut_edits": tuple(edit_context(v) for v in value.get("shortcut_edits", ())),
    }


def edit_context(value: dict[str, Any]) -> ShortcutEdit:
    """A saved edit context; its policy, owner anchor and capture state left in 0.5.2."""
    bindings = tuple(override_binding(v) for v in value.get("bindings", ()))
    targets = tuple(value["targets"])
    return ShortcutEdit(value["shortcut"], value["owner"], targets, value["id"], bindings)


def override_binding(value: dict[str, Any]) -> OverrideBinding:
    attachment = value["attachment"]
    return OverrideBinding(
        value["target"], attachment_from(attachment)
    )
