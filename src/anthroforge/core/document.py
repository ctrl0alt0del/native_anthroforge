"""Versioned authored state; snapshots share immutable geometry assets."""

from dataclasses import dataclass, field
from uuid import UUID, uuid4

from . import formula_index, object_registry
from .assembly import ExternalReference, ImportProvenance
from .construction import Control
from .document_index import DocumentIndex, build
from .entities import SCP, Workspace
from .guiding_surface import GuidingSurface
from .junctions import Junction
from .mirror_resolution import MirrorIndex
from .mirroring import MirrorRule, SharedMirrorTarget
from .reconstruction import EditingScope, Reconstruction
from .shortcut_edits import ShortcutEdit
from .shortcuts import DrivingShortcut, FormulaResult, Shortcut
from .skin import Skin, SkinStage


@dataclass(frozen=True, slots=True)
class Document:
    name: str = "Untitled"
    id: UUID = field(default_factory=uuid4)
    revision: int = 0
    metres_per_unit: float = field(default=1.0, init=False)
    entities: tuple[SCP, ...] = ()
    attachments_enabled: bool = True
    update_mode: str = "LIVE"
    workspaces: tuple[Workspace, ...] = (Workspace(),)
    controls: tuple[Control, ...] = ()
    objects: tuple[object_registry.Authored, ...] = ()
    junctions: tuple[Junction, ...] = ()
    shortcuts: tuple[Shortcut, ...] = ()
    driving_shortcuts: tuple[DrivingShortcut, ...] = ()
    formula_results: tuple[FormulaResult, ...] = ()
    shortcut_order: tuple[str, ...] = ()
    shortcut_edits: tuple[ShortcutEdit, ...] = ()
    mirror_rules: tuple[MirrorRule, ...] = ()
    shared_mirror_targets: tuple[SharedMirrorTarget, ...] = ()
    skin: Skin = field(default_factory=Skin)
    guiding_surface: GuidingSurface = field(default_factory=GuidingSurface)
    imports: tuple[ImportProvenance, ...] = ()
    external_references: tuple[ExternalReference, ...] = ()
    reconstruction: Reconstruction = field(default_factory=Reconstruction)
    editing_scope: EditingScope | None = None
    _excluded_tissues: frozenset[str] = field(default_factory=frozenset, repr=False, kw_only=True)
    _mirrors: MirrorIndex | None = field(default=None, repr=False, compare=False, kw_only=True)
    _index: DocumentIndex | None = field(default=None, repr=False, compare=False, kw_only=True)
    _registry: object_registry.ObjectRegistry | None = field(
        default=None, repr=False, compare=False, kw_only=True
    )
    _formulas: formula_index.FormulaIndex | None = field(
        default=None, repr=False, compare=False, kw_only=True
    )

    def __post_init__(self) -> None:
        if not self.name.strip():
            raise ValueError("Document name must not be empty.")
        if self.revision < 0:
            raise ValueError("Document revision must not be negative.")
        initialize_indexes(self)
        if self.guiding_surface.combined_passes:
            from .guide_passes import validate
            validate(self.index.entities, self.guiding_surface.combined_passes)
        if self.update_mode not in ("LIVE", "ON_RELEASE", "MANUAL"):
            raise ValueError("Invalid document update mode.")

    def entity(self, entity_id: str) -> SCP:
        if entity_id not in self.index.entities:
            raise ValueError(f"Unknown SCP: {entity_id}")
        return self.index.entities[entity_id]

    @property
    def mirrors(self) -> MirrorIndex:
        assert self._mirrors is not None
        return self._mirrors

    def control(self, control_id: str) -> Control:
        if control_id not in self.index.controls:
            raise ValueError(f"Unknown control: {control_id}")
        return self.index.controls[control_id]

    @property
    def registry(self) -> object_registry.ObjectRegistry:
        assert self._registry is not None
        return self._registry

    def object(self, object_id: str) -> object_registry.SceneObject:
        return self.registry.get(object_id)

    def skin_stage(self, name: str) -> SkinStage:
        if name == "envelope":
            return self.guiding_surface.layers[-1].stage
        if name == "scp_guide":
            return self.guiding_surface.layers[0].stage
        if name.startswith("layer_"):
            return self.guiding_surface.layer(name[6:]).stage
        return getattr(self.skin, name)

    @property
    def index(self) -> DocumentIndex:
        assert self._index is not None
        return self._index

    @property
    def formula_index(self) -> formula_index.FormulaIndex:
        assert self._formulas is not None
        return self._formulas


def initialize_indexes(document: Document) -> None:
    from .mirror_graph import install as mirror_graph
    from .mirror_resolution import build as mirrors

    object.__setattr__(document, "_index", build(document, document._index))
    object.__setattr__(document, "_registry", object_registry.build(document, document._registry))
    object.__setattr__(document, "_mirrors", mirrors(document, document._mirrors))
    mirror_graph(document)
    index = formula_index.build(
        document.driving_shortcuts, document.formula_results, document._formulas
    )
    object.__setattr__(document, "_formulas", index)
