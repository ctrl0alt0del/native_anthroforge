"""Application execution choices, independent of authored project state."""

from dataclasses import dataclass
from math import isfinite

DEFAULT_SCP_THICKNESS = 0.01
AUTOSAVE_MAX_FILES = 2_147_483_647


@dataclass(frozen=True)
class Preferences:
    routing_backend: str = "CUSTOM"
    routing_conversion_points: str = "ENDPOINTS"
    fiber_propagation: str = "SMOOTH_SHAPE"
    autosave_enabled: bool = True
    autosave_minutes: int = 5
    skin_tissue_surface: str = "FINISHED"
    scp_minimum_thickness: float = DEFAULT_SCP_THICKNESS

    contact_cache_slots: int = 0  # Zero selects the native CUDA planner.
    guide_update: str = "KINETIC"
    autosave_max_files: int = 10

    def __post_init__(self) -> None:
        if self.guide_update not in ("KINETIC", "HARMONIC"):
            raise ValueError("Guide update must be KINETIC or HARMONIC.")
        value = self.scp_minimum_thickness
        if type(value) not in (int, float) or not isfinite(value) or value <= 0:
            raise ValueError("Minimum SCP enclosure thickness must be a finite positive length.")
        validate_cache_slots(self.contact_cache_slots)
        self.validate_choices()
        self.validate_autosave()

    def validate_choices(self) -> None:
        if self.routing_backend not in ("CUSTOM", "PIQP"):
            raise ValueError("ROUTED solver must be CUSTOM or PIQP.")
        if self.routing_conversion_points not in ("ENDPOINTS", "ALL_POINTS"):
            raise ValueError("ROUTED conversion points must be ENDPOINTS or ALL_POINTS.")
        if self.fiber_propagation not in ("SMOOTH_SHAPE", "LOCAL_SURFACE"):
            raise ValueError("Fiber propagation must be SMOOTH_SHAPE or LOCAL_SURFACE.")
        if self.skin_tissue_surface not in ("FINISHED", "INFLATED_REST"):
            raise ValueError("Skin tissue surface must be FINISHED or INFLATED_REST.")

    def validate_autosave(self) -> None:
        if type(self.autosave_enabled) is not bool:
            raise ValueError("Autosave enabled must be true or false.")
        if type(self.autosave_minutes) is not int or not 1 <= self.autosave_minutes <= 1440:
            raise ValueError("Autosave interval must be a whole number from 1 to 1440 minutes.")
        limit = self.autosave_max_files
        if type(limit) is not int or not 1 <= limit <= AUTOSAVE_MAX_FILES:
            raise ValueError(
                f"Maximum autosaves must be a whole number from 1 to {AUTOSAVE_MAX_FILES}."
            )


def validate_cache_slots(value: int) -> None:
    if type(value) is not int or (value != 0 and not 1024 <= value <= 4194304):
        raise ValueError("Use 0 for automatic contact cache sizing or 1024 to 4194304 records.")
