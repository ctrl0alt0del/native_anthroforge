"""A project owns an ordered sequence of accepted, cumulative material surfaces."""

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from uuid import uuid4

from .guide_passes import CombinedPass
from .skin import SkinStage
from .skin_checkpoints import Checkpoint
from .skin_draft import AppliedDraftConfiguration, BuilderConfiguration, DraftSettings

ROOT = "root"


@dataclass(frozen=True, slots=True)
class GuideCheckpoint:
    id: str = ROOT
    stage: SkinStage = field(default_factory=SkinStage)

    action: str = ""
    kind: str = "DISPLACEMENT"
    prefix: str = ""
    count: int = 0
    sources: tuple[str, ...] = ()
    predecessor: str = ""
    first: bool = False
    transported: bool = False
    rigidrbf: bool = False

    @property
    def enclosure(self) -> bool:
        return self.id == ROOT or self.kind != "DISPLACEMENT"

    @property
    def output(self) -> str:
        return "scp_guide" if self.first or self.id == ROOT else "layer_" + self.id


@dataclass(frozen=True, slots=True)
class DetachedSupport:
    id: str
    objects: tuple[str, ...]
    positions: tuple[tuple[str, tuple[tuple[float, float, float], ...]], ...] = ()


@dataclass(frozen=True, slots=True)
class GuidingSurface:
    layers: tuple[GuideCheckpoint, ...] = (GuideCheckpoint(),)
    active: str = ROOT
    orphans: tuple[DetachedSupport, ...] = ()
    incomplete: bool = False
    draft_settings: DraftSettings = field(default_factory=DraftSettings)
    applied_draft: AppliedDraftConfiguration | None = None
    migration_draft: BuilderConfiguration | None = None
    checkpoints: tuple[Checkpoint, ...] = ()
    combined_passes: tuple[CombinedPass, ...] = ()
    prior_passes: tuple[CombinedPass, ...] | None = None
    reconciliation: str = "FAST"
    previously_built: bool = False

    def __post_init__(self) -> None:
        if self.reconciliation not in ("FAST", "FULL"):
            raise ValueError("Guide reconciliation must be FAST or FULL.")
        ids = tuple(row.id for row in self.layers)
        if not ids or len(set(ids)) != len(ids) or (self.active and self.active not in ids):
            raise ValueError("Invalid guide checkpoint order or drawing checkpoint.")
        if any(not key or not key.isascii() or not key.isalnum() for key in ids):
            raise ValueError("Invalid guide checkpoint identity.")

    def index(self, identity: str) -> int:
        for index, layer in enumerate(self.layers):
            if identity == layer.id:
                return index
        raise ValueError(f"Unknown guide checkpoint {identity}.")

    def layer(self, identity: str) -> GuideCheckpoint:
        if any(o.id == identity for o in self.orphans):
            return GuideCheckpoint(identity)
        return self.layers[self.index(identity)]

    @property
    def drawing(self) -> GuideCheckpoint:
        return self.layer(self.active) if self.active else GuideCheckpoint()

    def with_successor(self, support: str) -> "GuidingSurface":
        i = self.index(support) + 1
        if i < len(self.layers) and not self.layers[i].enclosure:
            return self
        step = GuideCheckpoint(uuid4().hex, predecessor=support, count=self.layers[i-1].count)
        return replace(self, layers=(*self.layers[:i], step, *self.layers[i:]))

    def published(self, stages: Mapping[str, SkinStage]) -> "GuidingSurface":
        rows = tuple(replace(row, stage=stages[row.output]) if row.output in stages else row for row in self.layers)
        return self if self.layers == rows else replace(self, layers=rows)


# Legacy construction records can still be decoded by the project reader.
GuideLayer = GuideCheckpoint
