"""Planning reads entity/asset counts only; it never traverses mesh samples."""

from pathlib import Path
from typing import TYPE_CHECKING, Any

from anthroforge.core.document import Document
from anthroforge.core.scheduling import Workload

if TYPE_CHECKING:
    from .resources import Resources
    from .session import Session


def surface_query(session: "Session", targets: Any, affected: int, document: Document) -> Workload:
    from . import surface_providers

    refs = (surface_providers.normalize(document, target) for target in targets)
    triangles = sum(surface_providers.triangle_count(document, session.assets, ref) for ref in refs)
    return Workload(affected=affected, candidates=len(targets), triangles=triangles)


def attachments(
    session: "Session", targets: set[str], captures: set[str], document: Document
) -> Workload:
    """An origin or joint capture reads one frame per side and no surface triangles."""
    count = sum(1 for item in document.entities if item.id in captures and item.parent)
    return Workload(
        entities=len(document.entities), affected=len(targets), recaptures=count, candidates=count
    )


def source_file(path: Path, document: Document) -> Workload:
    try:
        return Workload(entities=len(document.entities), bytes=path.stat().st_size)
    except OSError:
        return Workload(entities=len(document.entities))


def project_save(resources: "Resources", document: Document) -> Workload:
    from .resources import referenced

    used = referenced(document)
    sizes = [resources.meshes[key].mesh.counts for key in used["meshes"]]
    size = sum(
        vertices * 24 + corners * 8 + (faces + 1) * 8 for vertices, faces, corners, _, _ in sizes
    )
    size += sum(resources.paths[key].path.bytes for key in used["paths"])
    size += sum(len(resources.images[key].encoded) for key in used["images"])
    size += sum(resources.attachments[key].field.bytes for key in used["attachments"])
    size += sum(resources.bindings[key].bytes for key in used["bindings"])
    return Workload(entities=len(document.entities), bytes=size)
