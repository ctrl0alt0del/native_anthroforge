"""Import is atomic: failed/cancelled jobs never leave half-created SCPs."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from functools import partial
from pathlib import Path
from typing import TYPE_CHECKING, cast
from uuid import uuid4

from anthroforge.core.construction import Primitive
from anthroforge.core.document import Document
from anthroforge.core.entities import SCP
from anthroforge.core.jobs import Job
from anthroforge.core.results import EvaluationResult
from anthroforge.core.scheduling import Workload
from anthroforge.native.mesh import NativeCancellation

from . import authored_jobs, graph_assets
from .assets import Asset
from .operations import parent_for, require_name
from .presentation import include_created
from .task_workloads import source_file

if TYPE_CHECKING:
    from .session import Session


def import_graph(session: "Session", path: str, parent: str = "", name: str = "") -> dict[str, str]:
    """A graph SCP file (.afgraph) becomes a graph SCP; it records its own units and up axis.
    Since 0.5.2 a mesh enters through New SCP from mesh (the SCP graph editor)."""
    source = Path(path).resolve(strict=True)
    graph_assets.require_graph(source)
    entity = imported_entity(import_name(source, name), parent_for(session, parent))
    load = partial(graph_assets.source_asset, session.engine, source)
    return start(session, Load("Import " + source.name, load, partial(source_file, source)), entity)


def import_name(source: Path, name: str) -> str:
    """The given name, else the graph SCP's recorded bone name."""
    return require_name(name or graph_assets.recorded_name(source))


def add_graph(session: "Session", data: bytes, name: str, parent: str = "") -> dict[str, str]:
    """Add to document from the graph editor: its current graph SCP document, saved or not."""
    entity = imported_entity(require_name(name), default_parent(session, parent))
    load = partial(graph_assets.graph_asset, session.engine, data, name + graph_assets.EXTENSION)
    return start(session, Load("Add " + name, load, partial(data_size, len(data))), entity)


def default_parent(session: "Session", parent: str) -> str:
    """The given or selected SCP, else the document's root; an empty document takes a root."""
    roots = [e.id for e in session.document.entities if not e.parent]
    return parent_for(session, parent or (roots[0] if roots else ""))


def imported_entity(name: str, parent: str) -> SCP:
    """A graph SCP whose source asset the import job loads."""
    key = str(uuid4())
    return SCP(
        name, parent=parent, primitive=Primitive("GRAPH", source=key), result=EvaluationResult(key)
    )


@dataclass(frozen=True)
class Load:
    """What an import job reads: its label, the asset loader and the workload estimate."""

    label: str
    asset: Callable[[NativeCancellation], Asset]
    workload: Callable[[Document], Workload]


def start(session: "Session", load: Load, entity: SCP) -> dict[str, str]:
    job = authored_jobs.begin(session, partial(enqueue, session, load, entity))
    return {"entity_id": entity.id, "job_id": job}


def enqueue(session: "Session", load: Load, entity: SCP, origin: int) -> str:
    if any(item.id == entity.id for item in session.document.entities):
        return ""
    job = Job(
        load.label,
        frozenset((entity.id, "@hierarchy")),
        lambda document: document,
        lambda document, event: load.asset(cast(NativeCancellation, event)),
        lambda result: publish(session, entity, origin, result),
    )
    job.cancel = NativeCancellation(session.engine)
    job.retry = partial(enqueue, session, load, entity, origin)
    job.kind, job.workload = "mesh_import", load.workload
    return session.scheduler.submit(job)


def data_size(size: int, document: Document) -> Workload:
    return Workload(entities=len(document.entities), bytes=size)


def publish(session: "Session", entity: SCP, origin: int, asset: Asset) -> None:
    validate_parent(session, entity.parent)
    session.assets[entity.result.asset] = asset  # The primitive's source key (imported_entity).
    entity = with_construction(centered(session, entity, asset), asset)
    authored_jobs.publish(session, origin, partial(merge_entity, entity))
    include_created(session, {entity.id})
    if entity.parent:
        from .evaluation import request

        request(session, {entity.id}, {entity.id})


def centered(session: "Session", entity: SCP, asset: Asset) -> SCP:
    """Place the origin on the baked bone while keeping its geometry in source space."""
    bounds = asset.mesh.bounds
    center = tuple((low + high) / 2 for low, high in zip(bounds[:3], bounds[3:], strict=True))
    pose = session.engine.transform((*center, 0, 0, 0, 1, 1, 1))
    return replace(entity, matrix=pose, geometry_offset=tuple(-value for value in center))


def with_construction(entity: SCP, asset: Asset) -> SCP:
    """A graph SCP takes the Graph and Shape stage work of its file as its construction."""
    from . import graph_constructions, graph_skin_cache

    construction = graph_constructions.construction(graph_skin_cache.source(asset))
    return replace(entity, construction=construction)


def validate_parent(session: "Session", parent: str) -> None:
    if parent:
        session.document.entity(parent)
    elif session.document.entities:
        raise ValueError("Document already has a root; import under an existing SCP.")


def merge_entity(entity: SCP, document: Document) -> Document:
    if entity.id in document.index.entities:
        return document
    if entity.parent and entity.parent not in document.index.entities:
        return document
    return replace(document, entities=(*document.entities, entity))
