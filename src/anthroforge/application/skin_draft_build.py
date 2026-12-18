"""Worker-owned contract shared by draft surface builders."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from anthroforge.core.document import Document
from anthroforge.core.preferences import DEFAULT_SCP_THICKNESS
from anthroforge.native.mesh import GeometryEngine, Mesh
from anthroforge.native.skin_gaps import Scene

from .skin_capture import Capture
from .skin_checkpoint_assets import Bundle


@dataclass(frozen=True)
class DraftRequest:
    engine: GeometryEngine
    document: Document
    resources: Any
    cancel: int
    capture: Capture
    scene: Scene
    skeletal: bool = False
    minimum_thickness: float = DEFAULT_SCP_THICKNESS
    guide_update: str = "KINETIC"
    contact_cache_slots: int = 0
    checkpoint_stage: Any = None
    transport: Any = None
    target: str = ""

    @property
    def support_stage(self):
        return self.checkpoint_stage or self.document.guiding_surface.layers[0].stage


@dataclass(frozen=True)
class DraftOutput:
    mesh: Mesh
    details: dict[str, Any]
    checkpoints: tuple[Bundle, ...] = ()
    material: dict[str, Any] = field(default_factory=dict)


class CheckpointFailure(RuntimeError):
    def __init__(self, error: Exception, checkpoints: tuple[Bundle, ...]):
        super().__init__(str(error))
        self.checkpoints = checkpoints


@dataclass(frozen=True)
class BuilderSettingsPolicy:
    configuration: Callable[..., Any]
    encode: Callable[..., Any]
    configure: Callable[..., Any]
    contributor: Callable[..., Any]
    configure_contributor: Callable[..., Any]
    contributor_fields: frozenset[str]
    effective: Callable[..., Any]
    resources: Callable[..., set[str]]


@dataclass(frozen=True)
class DraftBuilder:
    version: int
    build: Callable[[DraftRequest], DraftOutput]
    settings: BuilderSettingsPolicy
    inputs: Callable[..., Any]
    capture: Callable[..., Capture]
    reason: Callable[..., str]
    signature: Callable[..., tuple[str, ...]]
    worker_threads: int = 0
