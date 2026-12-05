"""Resolve an ordinary curve against the current accepted skeletal guide."""

from dataclasses import replace
from typing import Any

from anthroforge.core import guide_support
from anthroforge.core.results import EvaluationResult
from anthroforge.native import guided_paths

from . import curve_sources, guided_knots, path_assets


def evaluate(engine: Any, document: Any, resources: Any, item: Any, cancel: int) -> Any:
    from . import guide_landmarks

    key, mesh = guide_landmarks.mesh(document, resources, guide_support.identity(item))
    frame = curve_sources.world(engine, document, item.id)
    evaluated = guided_knots.evaluated(document, resources, item, frame, cancel)
    asset = resources.paths.get(item.result.asset)
    previous = asset.path if asset and asset.guide_asset and asset.path.closed == item.path_closed else None
    path, faces = guided_paths.evaluate(mesh, frame, evaluated, cancel, previous)
    return path_assets.PathAsset(path, replace(item, result=EvaluationResult()), guide_asset=key, guide_faces=faces)


def accepted_path(engine, document, resources, item, cancel):
    from anthroforge.core.fibers import Fiber

    from . import guide_fibers

    operation = guide_fibers.evaluate if isinstance(item, Fiber) else evaluate
    return operation(engine, document, resources, item, cancel)
