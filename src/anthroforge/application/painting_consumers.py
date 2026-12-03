"""Explicit field-painting adapters; the lifecycle is independent of effect storage."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from anthroforge.core.scheduling import Workload

from . import tissue_painting

ALIASES = {"paint": "tissue_weights", "tissue_weights": "tissue_weights"}


@dataclass(frozen=True)
class Consumer:
    kind: str
    validate: Callable[..., Any]
    signature: Callable[..., Any]
    compute: Callable[..., Any]
    workload: Callable[..., Any]
    apply: Callable[..., Any]
    require: Callable[..., Any]
    read: Callable[..., Any]
    surface: Callable[..., Any]


def name(kind: str) -> str:
    if kind not in ALIASES:
        raise ValueError("Unknown painting consumer: " + kind)
    return ALIASES[kind]


def consumer(kind: str) -> Consumer:
    return {"tissue_weights": tissue}[name(kind)]()


def tissue() -> Consumer:
    return Consumer(
        "paint",
        tissue_painting.validate,
        tissue_painting.signature,
        tissue_painting.compute,
        tissue_painting_workload,
        apply_tissue,
        require_tissue,
        read_values,
        tissue_surface,
    )


def tissue_surface(context: Any, target: str, options: Any) -> Any:
    from . import tissue_inspection_stages as stages

    item = context.document.registry.records[target]
    return stages.result(item, options["stage"]).asset, stages.instance_frame(
        context, target, options["stage"]
    )


def tissue_painting_workload(context: Any, target: str, options: Any) -> Any:
    from . import tissue_inspection_stages as stages

    return Workload(triangles=stages.mesh(context, target, options["stage"]).counts[3])


def require_tissue(session: Any, target: str) -> None:
    from .tissue_operations import tissue

    tissue(session, target)


def apply_tissue(session: Any, value: Any) -> None:
    from . import tissue_strategy_operations

    result = value.asset
    field = tissue_painting.field(session, value.target, value.options)
    weights = result["resource"].values.tolist()
    if tuple(weights) != field.values:
        tissue_strategy_operations.field_set(
            session, value.target, field.name, weights, field.domain
        )


def read_values(asset: Any, offset: int, limit: int) -> tuple[int, list[float]]:
    values = asset["resource"].values
    return len(values), values[offset : offset + limit].tolist()
