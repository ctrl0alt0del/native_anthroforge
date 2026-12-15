"""Worker-owned skin stage bundles, independent of publication and editor state."""

from dataclasses import dataclass, field

from anthroforge.native.mesh import Mesh

from .skin_assets import SkinAsset
from .skin_checkpoint_assets import Bundle


@dataclass(frozen=True)
class ComputedStage:
    mesh: Mesh
    data: SkinAsset
    reference: SkinAsset | None = None
    sources: tuple[str, ...] = ()
    checkpoints: tuple[Bundle, ...] = ()
    mirror_meshes: dict[str, Mesh] = field(default_factory=dict)
    attachment: SkinAsset | None = None
    construction_generation: str = ""
    sequence: tuple = ()


class IncompleteBuild(Exception):
    def __init__(self, stages: dict[str, ComputedStage], error: Exception):
        super().__init__(str(error))
        self.stages = stages
