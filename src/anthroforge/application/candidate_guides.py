"""Evaluate guides in the isolated skeleton/variant proposal before dependent outputs."""

from dataclasses import replace
from typing import Any

from anthroforge.core.skin_draft import AppliedDraftConfiguration

from . import guiding_surface, skin_builder_configuration, skin_jobs, skin_stages
from .construction_policy import revisions
from .skin_builder_registry import BUILDERS


def requested_stage(document, name):
    if name.startswith("layer_") and document.guiding_surface.layer(name[6:]).enclosure:
        return "scp_guide"
    return name


def evaluate(context: Any, port: Any) -> None:
    name = requested_stage(context.document, port.output.removeprefix("skin_"))
    document = context.document
    config = skin_builder_configuration.automatic(document.guiding_surface)
    projected = skin_builder_configuration.projected(document, config)
    if name == "scp_guide" and guiding_surface.current(projected, context.resources):
        return
    build(context, projected, name, config)


def build(context, projected, name, config):
    document = context.document
    policy = skin_stages.policy(name)
    outputs = compute(context, projected, name, policy)
    reads = revisions(projected, policy.inputs(projected))
    stages = skin_jobs.accepted_stages(document, outputs, reads)
    skin_jobs.retain_resources(context, outputs, stages)
    retain(context, outputs, stages, config, reads)


def compute(context: Any, document: Any, name: str, policy: Any) -> Any:
    from anthroforge.core.preferences import Preferences

    from . import guide_attachment_transport

    options = context.preferences or Preferences()
    from .guide_reconciliation import route
    decision = route(document, context.resources) if name == "scp_guide" else None
    if decision and decision.reason:
        raise ValueError(decision.reason)
    if decision and decision.operation != "initial":
        return guide_attachment_transport.evaluate(context.engine, document, context.resources,
                                                   context.cancel, options.scp_minimum_thickness, options.guide_update)
    return policy.compute(context.engine, document, context.resources, context.cancel, options)


def retain(context: Any, outputs: Any, stages: Any, config: Any, reads: Any) -> None:
    bundles = tuple(b for output in outputs.values() for b in output.checkpoints)
    for bundle in bundles:
        context.resources.skin[bundle.asset.digest] = bundle.asset
    applied = AppliedDraftConfiguration(config, BUILDERS[config.builder].version) if "scp_guide" in stages else None
    update = skin_jobs.checkpoint_update(context, outputs, stages, reads, "")
    context.document = skin_jobs.merge(
        context.document, stages, applied=applied, checkpoints=bundles, update=update
    )


def failed(document: Any, name: str, reason: str) -> Any:
    stage = document.skin_stage(name)
    guide = document.guiding_surface.published({name: replace(stage, status="failed", error=reason)})
    return replace(document, guiding_surface=guide)
