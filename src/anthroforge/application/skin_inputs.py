"""Document-owned stage provenance and dispatch-time contributor observations."""

from typing import Any

from anthroforge.core import anatomical_surfaces, skin_sources
from anthroforge.core.results import Port, ReadRevision
from anthroforge.core.surface_references import SurfaceReference

from . import dependencies


def reference(source: skin_sources.Source) -> SurfaceReference:
    role = "SCP_GEOMETRY" if source.kind == "SCP" else "TISSUE_FINAL"
    return SurfaceReference(source.owner, role, source.instance)


def source_ports(source: skin_sources.Source) -> set[Port]:
    if source.kind in ("SCP", "TISSUE"):
        return anatomical_surfaces.inputs(reference(source))
    ports = {Port(source.owner, "path"), Port(source.owner, "pose")}
    if source.instance:
        ports.add(Port(source.instance, "mirror"))
    return ports


def envelope(document: Any) -> set[Port]:
    from .guiding_surface import inputs as skeletal_inputs
    from .skin_builder_registry import BUILDERS

    ports = BUILDERS[document.guiding_surface.draft_settings.backend].inputs(document)
    ports |= {Port(str(document.id), name) for name in ("skin_scope", "skin_envelope_settings")}
    return dependencies.closure(dependencies.graph(document), ports) | skeletal_inputs(document)


def construction(document: Any) -> set[Port]:
    ports = envelope(document) | {Port(str(document.id), "skin_topology_settings"), Port(str(document.id), "skin_scp_guide")}
    ports.add(Port(str(document.id), "skin_guide_scope"))
    ports.add(Port(str(document.id), "skin_" + document.guiding_surface.layers[-1].output))
    ports.update(set().union(*(source_ports(source) for source in skin_sources.guides(document))))
    ports.update(Port(row.id, "pose") for row in document.entities if not row.parent)
    for source in skin_sources.candidates(document):
        if source.kind == "TISSUE":
            ports.update(Port(source.owner, name) for name in ("base", "rest", "intrinsic"))
    return dependencies.closure(dependencies.graph(document), ports)


def topology(document: Any) -> set[Port]:
    return construction(document) | {Port(str(document.id), "skin_envelope")}


def reference_build(document: Any) -> set[Port]:
    ports = complete_build(document)
    ports.update(
        Port(str(document.id), name)
        for name in ("skin_envelope", "skin_topology", "skin_pending_topology")
    )
    return ports


def complete_build(document: Any) -> set[Port]:
    return construction(document) | {Port(str(document.id), "skin_deformation_settings")}


def revision(document: Any, port: Port) -> ReadRevision | None:
    if port.output == "guide_layer":
        return layer_alias(document, port)
    if port.owner != str(document.id):
        return None
    if port.output.startswith("guide_members_"):
        from .guide_layers import membership

        return membership(document, port)
    if port.output == "guide_scp_inputs":
        from .guiding_surface import signature

        return signature(document, port)
    return skin_revision(document, port)


def layer_alias(document: Any, port: Port) -> ReadRevision:
    """A GUIDE_LAYER reference reads its layer's guide output under the layer's own name."""
    from dataclasses import replace

    from anthroforge.core.guide_support import port as layer_port

    value = skin_revision(document, layer_port(document, port.owner))
    return replace(value, owner=port.owner, output=port.output)


def skin_revision(document: Any, port: Port) -> ReadRevision:
    if port.output == "guide_queue_inputs":
        return queue_revision(document, port)
    if port.output in ("skin_reference", "skin_update_mode"):
        value = getattr(document.skin, port.output.removeprefix("skin_"))
        return ReadRevision(port.owner, port.output, 0, 0, (value,))
    if port.output in ("skin_scope", "skin_guide_scope"):
        return scope_revision(document, port)
    if port.output.endswith("_settings") and port.output.startswith("skin_"):
        return settings_revision(document, port)
    if port.output.startswith("skin_layer_") or port.output in ("skin_scp_guide", "skin_envelope", "skin_topology", "skin_pending_topology", "skin_final"):
        result = document.skin_stage(port.output.removeprefix("skin_"))
        membership = (document.guiding_surface.layers[-1].id,) if port.output == "skin_envelope" else ()
        return ReadRevision(port.owner, port.output, result.authored_revision, result.revision, membership)
    raise ValueError("Unknown document skin output: " + port.output)


def scope_revision(document: Any, port: Port) -> ReadRevision:
    select = skin_sources.contributors if port.output == "skin_scope" else skin_sources.guides
    values = tuple(repr(source) for source in select(document))
    return ReadRevision(port.owner, port.output, 0, 0, values)


def build_signature(document: Any) -> tuple[str, ...]:
    from .skin_avbd_configuration import signature

    return signature(document)


def settings_revision(document: Any, port: Port) -> ReadRevision:
    from .skin_builder_registry import BUILDERS

    if port.output == "skin_envelope_settings":
        signature = BUILDERS[document.guiding_surface.draft_settings.backend].signature(document)
    else:
        settings = getattr(document.skin, port.output.removeprefix("skin_"))
        signature = (repr(settings), repr(document.skin.contributors))
    return ReadRevision(port.owner, port.output, 0, 0, signature)


def queue_revision(document, port):
    guide = document.guiding_surface
    steps = tuple((s.id, s.stage.data, s.predecessor) for s in guide.layers)
    peers = tuple((s.owner, document.object(s.owner).final_result.asset)
                  for s in skin_sources.contributors(document) if s.kind == "TISSUE")
    return ReadRevision(port.owner, port.output, 0, 0, (repr(steps), repr(peers)))
