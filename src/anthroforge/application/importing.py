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
from .operations import origin_if_empty, parent_for, require_name
from .presentation import include_created
from .task_workloads import source_file

if TYPE_CHECKING:
    from .session import Session


def import_mesh(
    session: "Session",
    path: str,
    units: float,
    parent: str = "",
    y_up: bool = False,
    name: str = "",
) -> dict[str, str]:
    """A mesh file becomes an imported SCP, a graph SCP file (.afgraph) a graph SCP; the graph
    file records its own units and up axis, so units and y_up apply to meshes only."""
    source = Path(path).resolve(strict=True)
    graph = graph_assets.is_graph(source)
    entity = imported_entity(session, import_name(source, name), parent_for(session, parent), graph)
    load = partial(graph_assets.source_asset, session.engine, source, units, y_up)
    return start(session, Load("Import " + source.name, load, partial(source_file, source)), entity)


def import_name(source: Path, name: str) -> str:
    """The given name, else a graph SCP's recorded bone name, else the file name's stem."""
    graph = graph_assets.is_graph(source)
    return require_name(name or (graph_assets.recorded_name(source) if graph else source.stem))


def add_graph(session: "Session", data: bytes, name: str, parent: str = "") -> dict[str, str]:
    """Add to document from the graph editor: its current graph SCP document, saved or not."""
    entity = imported_entity(session, require_name(name), default_parent(session, parent), True)
    load = partial(graph_assets.graph_asset, session.engine, data, name + graph_assets.EXTENSION)
    return start(session, Load("Add " + name, load, partial(data_size, len(data))), entity)


def default_parent(session: "Session", parent: str) -> str:
    """The given or selected SCP, else the document's root; an empty document takes a root."""
    roots = [e.id for e in session.document.entities if not e.parent]
    return parent_for(session, parent or (roots[0] if roots else ""))


def imported_entity(session: "Session", name: str, parent: str, graph: bool = False) -> SCP:
    entity = SCP(name, parent=parent, asset=str(uuid4()))
    kind = "GRAPH" if graph else "IMPORTED"
    entity = replace(
        entity,
        primitive=Primitive(kind, source=entity.asset),
        result=EvaluationResult(asset=entity.asset),
    )
    if parent:
        entity = replace(entity, attachment=origin_if_empty(session, parent, entity.attachment))
    return entity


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
    session.assets[entity.asset] = asset
    authored_jobs.publish(session, origin, partial(merge_entity, entity))
    include_created(session, {entity.id})
    if entity.parent:
        from .evaluation import request

        request(session, {entity.id}, {entity.id})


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
