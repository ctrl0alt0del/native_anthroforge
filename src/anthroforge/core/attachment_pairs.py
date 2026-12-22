"""Topology guidance is authored on the Membrane, independent of Tissue inflation."""
from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True, slots=True)
class AttachmentPair:
    id: str
    origin: tuple[int, ...]
    insertion: tuple[int, ...]
    group: str
    load: float = 1.

    def __post_init__(self):
        if not self.id or not self.group or not 0 < self.load < float('inf'):
            raise ValueError("Provide a named connection and positive load.")
        if min(len(self.origin), len(self.insertion)) < 2 or set(self.origin) & set(self.insertion):
            raise ValueError("Use two distinct attachment spans.")


@dataclass(frozen=True, slots=True)
class AttachmentField:
    domain: str
    mode: str
    pairs: tuple[AttachmentPair, ...]
    dividers: tuple[tuple[int, ...], ...]
    coordinates: tuple[tuple[float, float], ...]
    enabled: bool = False

    def __post_init__(self):
        if self.mode not in ('Shared', 'Grouped', 'Separate') or not self.domain:
            raise ValueError("Unknown attachment grouping or missing material domain.")
        if not self.pairs or len(set(p.id for p in self.pairs)) != len(self.pairs):
            raise ValueError("Use distinct attachment pair identities.")
        if any(len(row) != 2 or not all(map(isfinite, row)) for row in self.coordinates):
            raise ValueError("Invalid attachment direction field.")
