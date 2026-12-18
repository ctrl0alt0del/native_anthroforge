"""Owned envelope computation and binding resources, entirely on the coordinator worker."""

from typing import Any
from uuid import uuid4

from anthroforge.core.preferences import DEFAULT_SCP_THICKNESS
from anthroforge.native import skin_gaps

from . import skin_assets, skin_capture
from .skin_builder_registry import BUILDERS as BUILDERS
from .skin_draft_build import CheckpointFailure, DraftRequest
from .skin_results import ComputedStage


def evaluate(engine: Any, document: Any, resources: Any, cancel: int, skeletal: bool = False,
             minimum_thickness: float = DEFAULT_SCP_THICKNESS, guide_update: str = "KINETIC",
             contact_cache_slots: int = 0, target: str = "") -> ComputedStage:
    from . import guiding_surface

    capture_inputs = guiding_surface.capture if skeletal else skin_capture.capture
    capture = capture_inputs(engine, document, resources, cancel)
    scene = prepare_scene(engine, capture.geometry, cancel)
    try:
        return build(DraftRequest(engine, document, resources, cancel, capture, scene, skeletal,
                                  minimum_thickness, guide_update, contact_cache_slots, target=target))
    finally:
        scene.close()


def build(request: DraftRequest) -> ComputedStage:
    key = request.document.guiding_surface.draft_settings.backend
    builder = BUILDERS[key]
    try:
        output = builder.build(request)
    except CheckpointFailure as error:
        publish_prefix(request, error)
        raise
    try:
        bindings = request.scene.bind(output.mesh, request.cancel)
        info = envelope_metadata(request, output, key, builder.version)
        asset = skin_assets.create(binding_data(bindings, request.capture) | output.material, info)
        return constructed(request, output, asset)
    except Exception as error:
        raise CheckpointFailure(error, output.checkpoints) from error


def publish_prefix(request, error):
    from . import guide_instances
    from .skin_results import IncompleteBuild

    if not request.skeletal or not error.checkpoints:
        return
    if request.target and request.document.guiding_surface.previously_built:
        return
    steps = guide_instances.materialize(request, error.checkpoints)
    if steps and steps[-1].mesh is not None:
        last = steps[-1]
        stage = ComputedStage(last.mesh, last.data, checkpoints=error.checkpoints,
                              attachment=last.attachment, sequence=steps)
        raise IncompleteBuild({"scp_guide": stage}, error) from error


def constructed(request: Any, output: Any, asset: Any) -> ComputedStage:
    from .guide_attachment_capture import capture
    from .guide_instances import materialize

    definition = capture(request, output.mesh, asset, migrated=True) if request.skeletal else None
    triple = output.mesh, asset, definition
    sequence = materialize(request, output.checkpoints, triple) if request.skeletal else ()
    return ComputedStage(output.mesh, asset, checkpoints=output.checkpoints,
        attachment=definition, sequence=sequence,
                         construction_generation=str(uuid4()) if request.skeletal else "")


def envelope_metadata(request, output, key, version):
    return metadata(request.capture) | output.details | dict(
        builder=key, builder_version=version, guide_frame=root_frame(request.document),
        scp_minimum_thickness=request.minimum_thickness,
    )


def root_frame(document: Any) -> Any:
    root = next((entity for entity in document.entities if not entity.parent), None)
    return root.matrix if root else ()


def binding_data(bindings: dict[str, Any], capture: Any) -> dict[str, Any]:
    geometry = capture.geometry
    return bindings | dict(
        source_vertices=geometry.vertices,
        source_triangles=geometry.triangles,
        source_owners=geometry.owners,
        source_segments=geometry.segments,
        source_segment_owners=geometry.segment_owners,
    )


def metadata(capture: Any) -> dict[str, Any]:
    return dict(
        kind="envelope_binding",
        sources=[skin_capture.source_metadata(row) for row in capture.sources],
        warnings=list(capture.warnings),
    )


def prepare_scene(engine: Any, geometry: Any, cancel: int) -> Any:
    source = geometry.vertices, geometry.triangles, geometry.owners, geometry.policies
    return skin_gaps.create(engine, *source, cancel, geometry.segments, geometry.segment_owners)
