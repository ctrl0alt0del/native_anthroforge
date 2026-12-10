"""Authored deformation support intent, independent of accepted fields and obstacles."""

from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace

from .surface_references import SurfaceReference


@dataclass(frozen=True, slots=True)
class FiberSupportPolicy:
    """Bound surfaces always support the curve; overrides add or remove others.

    ``automatic`` once added every SCP to SCP-bound curves. A guide layer spans every bone,
    so it has no effect since 0.5.2; it stays readable until project format v3 drops it.
    """

    automatic: bool = True
    included: tuple[SurfaceReference, ...] = ()
    excluded: tuple[SurfaceReference, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.automatic, bool):
            raise ValueError("Automatic deformation supports must be a Boolean.")
        for values in (self.included, self.excluded):
            if len(set(values)) != len(values):
                raise ValueError("Deformation support overrides must be unique.")
        if set(self.included) & set(self.excluded):
            raise ValueError("A deformation support cannot be included and excluded.")

    def remapped(
        self, resolve: Callable[[SurfaceReference], SurfaceReference]
    ) -> "FiberSupportPolicy":
        return replace(
            self,
            included=tuple(dict.fromkeys(map(resolve, self.included))),
            excluded=tuple(dict.fromkeys(map(resolve, self.excluded))),
        )


def selected_targets(
    parents: Iterable[SurfaceReference], policy: FiberSupportPolicy
) -> tuple[SurfaceReference, ...]:
    """The bound surfaces plus inclusions, less exclusions; a bound surface is never excluded."""
    parents = set(parents)
    return tuple(sorted((parents | set(policy.included)) - set(policy.excluded) | parents))
