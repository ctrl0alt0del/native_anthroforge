"""A project owns an ordered sequence of accepted, cumulative material surfaces."""

from dataclasses import dataclass, field, replace
from typing import Mapping
from uuid import uuid4

from .guide_passes import CombinedPass
from .skin import SkinStage
from .skin_checkpoints import Checkpoint
from .skin_draft import AppliedDraftConfiguration, BuilderConfiguration, DraftSettings

ROOT = "root"


@dataclass(frozen=True, slots=True)
class GuideLayer:
    id: str = ROOT
    stage: SkinStage = field(default_factory=SkinStage)

    @property
    def output(self) -> str:
        return "scp_guide" if self.id == ROOT else "layer_" + self.id


@dataclass(frozen=True, slots=True)
class GuidingSurface:
    layers: tuple[GuideLayer, ...] = (GuideLayer(),)
    active: str = ROOT
    draft_settings: DraftSettings = field(default_factory=DraftSettings)
    applied_draft: AppliedDraftConfiguration | None = None
    migration_draft: BuilderConfiguration | None = None
    checkpoints: tuple[Checkpoint, ...] = ()
    combined_passes: tuple[CombinedPass, ...] = ()
    prior_passes: tuple[CombinedPass, ...] | None = None

    def __post_init__(self) -> None:
        ids = tuple(row.id for row in self.layers)
        if not ids or ids[0] != ROOT or len(set(ids)) != len(ids) or self.active not in ids:
            raise ValueError("Invalid guiding surface layer order or drawing layer.")
        if any(not key or not key.isascii() or not key.isalnum() for key in ids):
            raise ValueError("Invalid guiding surface layer identity.")

    def index(self, identity: str) -> int:
        for index, layer in enumerate(self.layers):
            if identity == layer.id:
                return index
        raise ValueError(f"Unknown guiding surface layer {identity}.")

    def layer(self, identity: str) -> GuideLayer:
        return self.layers[self.index(identity)]

    @property
    def drawing(self) -> GuideLayer:
        return self.layer(self.active)

    def with_successor(self, support: str) -> "GuidingSurface":
        if self.index(support) + 1 < len(self.layers):
            return self
        return replace(self, layers=(*self.layers, GuideLayer(uuid4().hex)))

    def published(self, stages: Mapping[str, SkinStage]) -> "GuidingSurface":
        rows = tuple(replace(row, stage=stages[row.output]) if row.output in stages else row for row in self.layers)
        return self if self.layers == rows else replace(self, layers=rows)
