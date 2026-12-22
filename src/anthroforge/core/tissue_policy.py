"""Construction capabilities own tissue eligibility, independent of anatomy labels."""

from collections.abc import Mapping

from . import inflation_modes as strategies
from .construction import Curve
from .fibers import Fiber
from .membranes import DirectMembrane, Membrane
from .points import Anchor
from .surfaces import Surface
from .tissues import TissueVCP


def domain(source: object) -> str:
    if isinstance(source, Anchor):
        return "POINT"
    if isinstance(source, Fiber):
        return "CURVE"
    if isinstance(source, Membrane):
        return "SURFACE"
    raise ValueError("VCP construction requires an Anchor, Fiber or Membrane.")


def guided(source: object) -> bool:
    try:
        domain(source)
    except ValueError:
        return False
    return True


def closed_axes(source: Surface, records: Mapping[str, object]) -> bool:
    return source.close_across or any(
        isinstance(c := records.get(u.curve), Curve) and c.closed for u in source.curves
    )


def inflation_modes(source: object, records: Mapping[str, object]) -> frozenset[str]:
    kind = domain(source)
    if kind != "SURFACE":
        return strategies.POINT if kind == "POINT" else strategies.CURVE
    if isinstance(source, DirectMembrane):
        return frozenset(strategies.DIRECT)
    assert isinstance(source, Surface)
    return strategies.surface(source.kind, closed_axes(source, records))


def validate(tissue: TissueVCP, records: Mapping[str, object]) -> None:
    source = records.get(tissue.source)
    modes = inflation_modes(source, records)
    for part in tissue.parts:
        for side in (part.a, part.b):
            strategies.require(side.inflation.mode, modes, f"Tissue source {tissue.source}")
            if side.pins and not isinstance(source, DirectMembrane):
                raise ValueError("Constrained field pins require a Direct Membrane.")
        for side in (part.a, part.b) if tissue.both_sides else (part.a,):
            validate_smoothing(side)
    validate_strategies(tissue, source)
    validate_surface(tissue, source, records)
    validate_targets(tissue, records)


def validate_targets(tissue: TissueVCP, records: Mapping[str, object]) -> None:
    from .anatomical_surfaces import reference

    for row in tissue.constraints:
        if row.reference is not None:
            reference(row.reference.target, records, row.reference.role)


def validate_smoothing(side: object) -> None:
    from .tissue_settings import TissueSide

    assert isinstance(side, TissueSide)
    if side.smoothing.mode != "OFF" and side.inflation.mode not in strategies.HEIGHT_SMOOTHING:
        raise ValueError(
            "Height smoothing requires muscle grid inflation or a Direct Membrane."
        )


def validate_surface(tissue: TissueVCP, source: object, records: Mapping[str, object]) -> None:
    validate_placement(tissue, source)
    if not tissue.both_sides:
        return
    if not isinstance(source, Surface):
        raise ValueError("Two-sided tissue requires a compatible membrane.")
    if closed_axes(source, records):
        raise ValueError("Two-sided tissue requires open material axes.")
    modes = {s.inflation.mode for p in tissue.parts for s in (p.a, p.b)}
    if modes - strategies.TWO_SIDED:
        raise ValueError(
            "Two-sided composition requires muscle grid inflation or a Direct Membrane."
        )


def validate_placement(tissue: TissueVCP, source: object) -> None:
    from .membrane_shape import Morphology

    if not (tissue.placement or tissue.neutral or tissue.morphology != Morphology()):
        return
    if not isinstance(source, DirectMembrane) or tissue.both_sides:
        raise ValueError("Placement and morphology require a one-sided Direct Membrane.")
    law = tissue.parts[0].a.inflation
    if law.mode == "MEDIAL_SPOKES" and law.spoke_split:
        raise ValueError("Keep the backing panel stationary for placed Tissue.")


def sources(item: object) -> tuple[str, ...]:
    return (item.source,) if isinstance(item, TissueVCP) else ()


def region_masks(tissue: TissueVCP) -> tuple[str, ...]:
    mode = tissue.parts[0].a.inflation.mode
    groups = {
        "RADIAL": (),
        "PROFILE": ("BACKING", "ENDPOINTS"),
        "NORMAL": ("BACKING", "BOUNDARY", "SUSPENSION"),
    }
    return (
        "ALL",
        *groups.get("NORMAL" if mode in strategies.SHELL else mode, ("BOUNDARY",)),
        *(f.name for f in tissue.fields if f.name != "INFLATION"),
    )


def validate_strategies(tissue: TissueVCP, source: object) -> None:
    modes = {p.a.inflation.mode for p in tissue.parts}
    if tissue.crop.enabled and modes - strategies.GRID:
        raise ValueError("Material cropping requires muscle grid inflation.")
    if tissue.relaxation.mode != "NONE" and modes & strategies.GRID:
        raise ValueError(
            "Relaxation requires radial, profile or shell inflation. "
            "Muscle grid modes retain height smoothing."
        )
    masks = region_masks(tissue)
    if any(r.mask not in masks for r in tissue.constraints):
        raise ValueError("Constraint mask unavailable; choose a supported region or custom field.")
    validate_fields(tissue, modes)


def validate_fields(tissue: TissueVCP, modes: set[str]) -> None:
    for field in tissue.fields:
        if field.name == "INFLATION" and (field.domain != "BASE" or modes - strategies.SHELL):
            raise ValueError("The inflation field requires the Base domain of normal-shell tissue.")
        if not field.values:
            raise ValueError(
                "A custom tissue field needs explicit weights, including explicit zeros."
            )
