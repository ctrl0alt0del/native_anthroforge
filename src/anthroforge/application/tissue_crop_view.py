"""A transient material-local cutaway using the shared world-space section query."""

from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from anthroforge.core.tissue_settings import TissueCrop

from . import tissue_inspection, tissue_inspection_stages


@dataclass(frozen=True)
class CropView:
    target: str
    settings: TissueCrop
    plane: tuple[float, ...]


def world_plane(settings: TissueCrop, frame: Any) -> tuple[float, ...]:
    normal = np.array(settings.normal, dtype=float)
    local = np.append(normal, -np.dot(normal, settings.origin))
    plane = np.linalg.solve(np.asarray(frame).reshape(4, 4).T, local)
    plane /= np.linalg.norm(plane[:3])
    return tuple(float(v) for v in (plane if settings.positive else -plane))


def updated(previous: CropView | None, target: str, changes: dict[str, Any]) -> TissueCrop:
    if changes.keys() - TissueCrop.__dataclass_fields__.keys():
        raise ValueError("Unknown inspection crop setting.")
    prior = previous.settings if previous and previous.target == target else TissueCrop()
    values = {k: tuple(v) if k in ("origin", "normal") else v for k, v in changes.items()}
    return replace(prior, **values)


def configure(session: Any, target: str, changes: dict[str, Any]) -> dict[str, Any]:
    inspection = session.tissue_inspection
    settings = updated(inspection.crop, target, changes)
    frame = tissue_inspection_stages.instance_frame(session, target, "final")
    plane = world_plane(settings, frame)
    if settings.enabled:
        result = tissue_inspection.start(session, "section", target, stage="final", plane=plane)
    else:
        current = inspection.values.get("section")
        if current and current.target == target:
            tissue_inspection.cancel(session, "section")
        result = dict(state="idle")
    inspection.crop = CropView(target, settings, plane)
    return dict(result, plane=list(plane), enabled=settings.enabled)
