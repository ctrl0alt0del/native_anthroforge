"""Authoring capabilities of construction targets, independent of UI presentation."""

from .construction import Control, Curve
from .entities import SCP
from .tissues import TissueVCP


def component_editing(item: object) -> bool:
    if isinstance(item, (Control, Curve, TissueVCP)):
        return True
    return isinstance(item, SCP) and bool(item.primitive)
