"""Contextual action choices stay one click away across workbench tools."""

import re
from pathlib import Path

QML = Path(__file__).parents[1] / "src/anthroforge/desktop/qml"


def test_contextual_tools_keep_actions_out_of_secondary_dropdowns():
    panels = {QML / "WorkbenchToolStrip.qml", *QML.glob("*Tools.qml"), *QML.glob("*ToolStrip.qml")}
    for panel in panels:
        source = panel.read_text(encoding="utf-8")
        selectors = re.findall(r"\b(?:UiCombo|ComboBox)\s*\{", source)
        assert len(selectors) <= 1, f"Use ToolIcon buttons for actions in {panel.name}"
        if selectors:
            assert "ToolIcon {" in source, panel.name


def test_membrane_tool_icons_are_present_and_named():
    source = (QML / "MembraneTools.qml").read_text(encoding="utf-8")
    icons = re.findall(r'\["[^"]+", "([a-z-]+)"', source)
    assert len(icons) == 19
    assert all(f'["{action} pin",' in source for action in ("Add", "Move", "Remove"))
    assert all((QML / "icons" / f"{name}.svg").is_file() for name in icons)
    assert "delegate: ToolIcon {" in source and "text: modelData" in source
    assert "checked: tools.sheet.action" in source
