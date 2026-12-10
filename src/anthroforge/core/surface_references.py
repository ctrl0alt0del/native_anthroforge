"""Anatomical targets have explicit surface roles independent of their presentation."""

from dataclasses import dataclass

ROLES = frozenset(("SCP_GEOMETRY", "TISSUE_BASE", "TISSUE_FINAL", "GUIDE_LAYER"))
"""GUIDE_LAYER names a guiding surface layer by its id (0.5.2): it is no document object."""


@dataclass(frozen=True, slots=True, order=True)
class SurfaceReference:
    target: str
    role: str = "SCP_GEOMETRY"
    instance: str = ""

    def __post_init__(self) -> None:
        if not self.target or self.role not in ROLES:
            raise ValueError("An anatomical surface needs an identity and explicit valid role.")


@dataclass(frozen=True, slots=True)
class CapturedSurface:
    reference: SurfaceReference
    material_asset: str

    def __post_init__(self) -> None:
        if not self.material_asset:
            raise ValueError("A captured surface requires owned material geometry.")
