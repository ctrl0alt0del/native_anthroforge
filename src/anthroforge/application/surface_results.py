"""Accepted layout identity belongs to the result, including while authored edits are Manual."""

from dataclasses import dataclass, replace
from uuid import uuid4
from typing import Any

from anthroforge.core.surfaces import Surface


@dataclass(frozen=True)
class ChartedGeometry:
    mesh: Any
    chart: Any


def register(assets: Any, item: Any, geometry: Any, key: str, label: str) -> Any:
    from .assets import Asset

    chart = ""
    if isinstance(geometry, ChartedGeometry):
        chart = str(uuid4())
        assets[chart] = Asset(geometry.chart, "guided material layout", "", 1.0, False)
        geometry = geometry.mesh
    assets[key] = Asset(geometry, label, "", 1.0, False)
    return replace(item, accepted_chart=chart) if isinstance(item, Surface) else item


def accepted(item: Surface, result: Any) -> Surface:
    if result.status != "ready":
        return replace(item, result=result)
    parts = ("main", *(branch.id for branch in item.branches))
    return replace(item, result=result, accepted_kind=item.kind, accepted_parts=parts)
