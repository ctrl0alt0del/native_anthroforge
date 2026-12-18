"""Captured skin intent is independent of pending settings and later UI changes."""

from dataclasses import dataclass, replace
from typing import Any

from anthroforge.core.jobs import ObsoleteInputs
from anthroforge.core.results import Port
from anthroforge.core.skin_draft import BuilderConfiguration

from . import skin_builder_configuration as builders
from .guide_follow_plans import Transport


@dataclass(frozen=True)
class Intent:
    configuration: BuilderConfiguration
    epoch: int
    automatic: bool = False
    operation: str = "ordinary"
    contact_cache_slots: int = 0
    transport: Transport | None = None
    target: str = ""
    generation: str = ""
    reason: str = ""

    def project(self, document: Any) -> Any:
        guide = document.guiding_surface
        config = self.configuration
        if guide.applied_draft and config == guide.applied_draft.configuration:
            config = builders.for_guide(guide)
        return builders.projected(document, config)


def configuration(guide, stage, automatic):
    from anthroforge.core import skin_avbd_settings

    selected = guide.draft_settings.configuration()
    current = builders.automatic(guide)
    if automatic or stage not in ("scp_guide", "envelope", "construction"):
        return current
    if stage != "scp_guide" and any(skin_avbd_settings.decode(r).batches for r in (current, selected)):
        return current
    return selected


def capture(session, stage, automatic=False, config=None, target="") -> Intent:
    skin = session.document.guiding_surface
    config = config or configuration(skin, stage, automatic)
    slots = session.preferences.value.contact_cache_slots
    intent = Intent(config, session.skin_pipeline.epoch, automatic, contact_cache_slots=slots)
    return skeletal(session, intent, target) if stage == "scp_guide" else intent


def skeletal(session, intent, target=""):
    from .guide_reconciliation import route

    doc = intent.project(session.document)
    pipeline = session.skin_pipeline
    decision = route(doc, session.resources, target, pipeline.fit_only)
    if decision.reason:
        return replace(intent, operation="blocked", reason=decision.reason)
    if decision.operation in ("initial", "full"):
        stage = doc.guiding_surface.layer(target).stage if target else None
        generation = stage.construction_generation if stage else ""
        return replace(intent, operation=decision.operation, target=target, generation=generation)
    work = Transport(pipeline.follow_plans, pipeline.fit_only, pipeline.rigidrbf_bindings)
    return replace(intent, operation="transport", transport=work)


def require_route(intent, doc, resources):
    from .guide_reconciliation import route

    fit = bool(intent.transport and intent.transport.fit_only)
    decision = route(doc, resources, intent.target, fit)
    if decision.reason:
        raise ValueError(decision.reason)
    operation = decision.operation
    if operation in ("legacy", "rigidrbf"):
        operation = "transport"
    if operation != intent.operation:
        raise ObsoleteInputs("Guide operation changed before execution.")


def require(session: Any, intent: Intent, stage: str) -> None:
    if intent.target:
        row = session.document.guiding_surface.layer(intent.target)
        if row.stage.construction_generation != intent.generation:
            raise ObsoleteInputs("The requested guide generation changed.")
    if intent.epoch != session.skin_pipeline.epoch:
        raise ObsoleteInputs("Skin target intent changed before publication.")
    if not stage.startswith("layer_") and stage not in ("scp_guide", "envelope") and session.document.skin.update_mode != "FINAL":
        raise ObsoleteInputs("Final pipeline work is no longer requested.")


def prepare(session: Any, intent: Intent, stage: str, document: Any) -> tuple[Any, Any, Any]:
    require(session, intent, stage)
    options = replace(session.preferences.value, contact_cache_slots=intent.contact_cache_slots)
    return document, session.resources.snapshot(), options


def inputs(intent: Intent, policy: Any, document: Any) -> Any:
    ports = policy.inputs(intent.project(document))
    if "scp_guide" in policy.outputs and document.guiding_surface.layers[0].prefix:
        ports.add(Port(str(document.id), "guide_queue_inputs"))
    if "envelope" in policy.outputs:
        ports.add(Port(str(document.id), "skin_" + document.guiding_surface.layers[-1].output))
    if "topology" in policy.outputs or "final" in policy.outputs:
        ports.add(Port(str(document.id), "skin_update_mode"))
    return ports
