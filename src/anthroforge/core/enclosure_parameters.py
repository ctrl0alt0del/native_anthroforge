"""Authorable AVBD parameters in their native units."""

from dataclasses import asdict, dataclass
from math import isfinite

from .skin_validation import bounded, integer


@dataclass(frozen=True, slots=True)
class Parameter:
    key: str
    label: str
    minimum: float
    maximum: float | None
    step: float
    decimals: int
    hint: str
    object_name: str = ""

    def validate(self, value: float) -> None:
        if self.maximum is None:
            if type(value) not in (float, int) or not isfinite(value) or value <= self.minimum:
                raise ValueError(f"{self.label} must be finite and greater than {self.minimum}.")
        elif self.decimals:
            bounded(self.label, value, self.minimum, self.maximum)
        else:
            integer(self.label, value, self.minimum, self.maximum)


PATCH_DENSITY = Parameter(
    "patch_remesh_density", "Patch remesh density (×)", 0, None, 0.25, 2,
    "Multiplies the starting vertex target for each new Follow Geometry or limb patch.",
    "guidePatchRemeshDensity",
)


PARAMETERS = (
    Parameter("root_vertices", "Initial root vertices", 4, 500000, 1, 0,
              "Vertex target for the first SCP enclosure. Later stages can add vertices.", "skinRootVertices"),
    PATCH_DENSITY,
    Parameter("bending_multiplier", "Bending stiffness multiplier", 0, 100, 0.1, 3,
              "Multiplier on AVBD enclosure bending stiffness.", "guideBendingMultiplier"),
    Parameter("material_length_ratio", "New triangle rest length ratio", 0, None, 0.05, 4,
              "Positive ratio for the rest lengths of newly added triangle edges."),
    Parameter("stop_motion", "Tightening stop motion", 0, 0.1, 0.001, 4,
              "Displacement threshold in normalized enclosure coordinates."),
    Parameter("remesh_quality_passes", "Remesh quality passes", 1, 3, 1, 0,
              "Maximum number of quality passes on a newly remeshed patch."),
)


def inspect(config):
    defaults = type(config).__dataclass_fields__
    return [asdict(p) | dict(value=getattr(config, p.key), default=defaults[p.key].default) for p in PARAMETERS]


def validate(config):
    for parameter in PARAMETERS:
        parameter.validate(getattr(config, parameter.key))
