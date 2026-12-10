"""Automatic attachment searches cannot capture a surface generated from the same path."""

from anthroforge.core import anatomical_surfaces
from anthroforge.core.document import Document
from anthroforge.core.results import Port
from anthroforge.core.surface_references import SurfaceReference

from . import dependencies, surface_providers


def eligible(document: Document, curve: str) -> tuple[SurfaceReference, ...]:
    downstream = dependencies.affected(document, {Port(curve, "path")})
    return tuple(
        sorted(
            ref
            for ref in surface_providers.references(document)
            if ref.role != "TISSUE_BASE"
            and ref.target not in downstream
            and anatomical_surfaces.usable(surface_providers.result(document, ref))
        )
    )


def require_attachable(target: SurfaceReference) -> None:
    """Spec 8: objects attach to guide layers and tissues; SCP geometry is read-only."""
    if target.role == "SCP_GEOMETRY":
        raise ValueError("Attach to a guide layer or a tissue; SCP surfaces are read-only.")


def require_independent(document: Document, curve: str, target: SurfaceReference) -> None:
    reads = surface_providers.ports(document, (target,))
    if Port(curve, "path") in dependencies.closure(dependencies.graph(document), reads):
        raise ValueError("A Curve cannot attach to a surface that consumes its own path.")
