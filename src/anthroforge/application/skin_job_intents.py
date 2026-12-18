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
    operation: str = "build"
    contact_cache_slots: int = 0
    transport: Transport | None = None

    def project(self, document: Any) -> Any:
        return builders.projected(document, self.configuration)


def configuration(guide, stage, automatic):
    from anthroforge.core import skin_avbd_settings

    selected = guide.draft_settings.configuration()
    current = builders.automatic(guide)
    if automatic or stage not in ("scp_guide", "envelope", "construction"):
        return current
    if stage != "scp_guide" and any(skin_avbd_settings.decode(r).batches for r in (current, selected)):
        return current
    return selected


def capture(session: Any, stage: str, automatic: bool = False, config: Any = None) -> Intent:
    skin = session.document.guiding_surface
    config = config or configuration(skin, stage, automatic)
    from .guide_attachment_transport import operation

    document = builders.projected(session.document, config)
    update = automatic and stage == "scp_guide"
    action = operation(document, session.resources) if update else "build"
    slots = session.preferences.value.contact_cache_slots
    pipeline = session.skin_pipeline
    work = Transport(pipeline.follow_plans, pipeline.fit_only) if action == "transport" else None
    return Intent(config, pipeline.epoch, automatic, action, slots, work)


def require(session: Any, intent: Intent, stage: str) -> None:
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
