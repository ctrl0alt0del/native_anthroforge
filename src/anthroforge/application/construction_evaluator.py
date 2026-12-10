"""Worker-owned construction evaluation: a graph SCP's hooked surface, or an imported mesh."""

from typing import Any

from anthroforge.core.construction import Control
from anthroforge.core.document import Document
from anthroforge.core.entities import SCP
from anthroforge.core.results import geometry_asset
from anthroforge.native import construction as native
from anthroforge.native.mesh import GeometryEngine, Mesh, NativeCancellation
from anthroforge.native.topology import draft, finalize

from .object_frames import Frames


class Evaluation:
    def __init__(
        self,
        engine: GeometryEngine,
        document: Document,
        meshes: dict[str, Mesh],
        cancel: NativeCancellation,
        graphs: dict[str, Any] | None = None,
    ) -> None:
        self.engine, self.document, self.meshes, self.cancel = engine, document, meshes, cancel
        self.graphs = graphs if graphs is not None else {}  # Graph SCP assets by key.
        self.transforms = Frames(engine, document)

    def follow_frame(self, control: Control) -> tuple[float, ...]:
        frame = self.transforms.world(control.follow)
        return native.matrix(self.engine, frame, control.matrix)

    def construct(self, entity: SCP) -> Mesh:
        if entity.primitive is None:
            raise ValueError(f"{entity.name} has no construction to evaluate.")
        return draft(self.source_mesh(entity, entity.primitive.source), self.cancel.handle)

    def source_mesh(self, entity: SCP, source: str) -> Mesh:
        """An imported mesh as stored; a graph SCP's surface derived from its asset and its
        construction (specification_052 §4.1)."""
        if entity.construction is None:
            return self.meshes[source]
        if source not in self.graphs:
            raise ValueError(f"{entity.name} needs its graph asset to be evaluated.")
        from . import graph_skin_cache

        asset = self.graphs[source]
        return graph_skin_cache.mesh(self.engine, asset, entity.construction, self.cancel.handle)

    def geometry(self, entity: SCP) -> Mesh:
        from .graph_hooks import hooked

        mesh = self.construct(hooked(self.engine, self.document, entity, self.graphs))
        return finalize(mesh, self.meshes.get(geometry_asset(entity)), self.cancel.handle)
