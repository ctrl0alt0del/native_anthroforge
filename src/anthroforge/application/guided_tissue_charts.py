"""Capture the profiled chart and the clipped guide as distinct, immutable material domains."""

from typing import Any
from uuid import uuid4

from anthroforge.core.tissue_base import TissueBaseState
from anthroforge.core.tissue_parts import active
from anthroforge.native import guided_charts, tissue_inflation, tissue_parts, topology

from . import tissue_construction
from .tissue_output import TissueOutput


def capture(engine: Any, doc: Any, resources: Any, item: Any, source: Any, frame: Any, cancel: int) -> TissueOutput:
    footprint = resources.meshes[source.result.asset].mesh
    if source.accepted_chart not in resources.meshes:
        raise ValueError("Evaluate the guided surface to publish its material layout.")
    layout = resources.meshes[source.accepted_chart].mesh
    refined = tissue_inflation.refine(layout, item.resolution, cancel)
    patch = guided_charts.refine(footprint, item.resolution, cancel)
    bound, fitted = guided_charts.capture(patch, refined, cancel)
    previous = resources.meshes.get(item.base_result.asset)
    base = topology.finalize_surface(tissue_inflation.source(bound, frame, cancel), previous.mesh if previous else None, cancel)
    chart = topology.finalize_surface(tissue_inflation.source(fitted, frame, cancel), None, cancel)
    state = TissueBaseState("SURFACE", parts=source.accepted_parts, chart=str(uuid4()))
    return TissueOutput(mesh=base, chart=chart, base=state)


def inflate(patch: Any, chart: Any, item: Any, cancel: int) -> TissueOutput:
    parts = active(item)
    first, reports = side(patch, chart, parts, "a", item.reverse, item.both_sides, cancel)
    if not item.both_sides:
        return TissueOutput(mesh=first, diagnostics=reports)
    second, other = side(patch, chart, parts, "b", not item.reverse, True, cancel)
    combined = tissue_parts.compose(first, second, item.reverse, cancel)
    return TissueOutput(mesh=combined, diagnostics=reports + other)


def side(patch: Any, chart: Any, parts: Any, name: str, reverse: bool, paired: bool, cancel: int) -> Any:
    evaluated, reports = tissue_construction.muscle_side(chart, parts, name, reverse, paired, cancel)
    return guided_charts.transfer(patch, chart, evaluated, cancel), reports
