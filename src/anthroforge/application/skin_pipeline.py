"""One skin-domain planner, using the existing coordinator for every execution."""

from dataclasses import replace
from functools import cached_property
from typing import Any

from anthroforge.core import skin_sources
from anthroforge.core.guide_batch_copy import lost_scp_mirrors
from anthroforge.core.skin_pipeline import Condition, plan

from . import (
    skin_assessment,
    skin_job_intents,
    skin_jobs,
    skin_stages,
    skin_state_inputs,
    skin_update_tasks,
)
from . import skin_builder_configuration as builders
from .construction_policy import revisions
from .service_lifecycle import Event, Service

KINDS = frozenset("skin_" + stage for stage in (*skin_stages.POLICIES, "deformation"))


def attach(session: Any) -> Service:
    session.skin_pipeline = Pipeline(session)
    runtime = session.skin_pipeline
    return Service(
        "skin_pipeline",
        (
            (Event.DOCUMENT_CHANGED, runtime.changed),
            (Event.SYNCHRONIZE, runtime.synchronize),
            (Event.GESTURE_BEGIN, runtime.begin),
            (Event.GESTURE_COMMITTED, runtime.committed),
            (Event.HISTORY_RESTORED, runtime.restored),
            (Event.CLOSE, runtime.close),
        ),
    )


def anatomy_key(document: Any) -> Any:
    document = builders.projected(document, builders.automatic(document.guiding_surface))
    sources = skin_sources.contributors(document)
    from .skin_builder_registry import BUILDERS

    ports = BUILDERS[document.guiding_surface.draft_settings.backend].inputs(document)
    return sources, revisions(document, ports), builder_key(document)


def builder_key(document: Any) -> Any:
    from .skin_builder_registry import BUILDERS

    builder = BUILDERS.get(document.guiding_surface.draft_settings.backend)
    return builder.signature(document) if builder else ()


def guide_inputs(document: Any, intent: skin_job_intents.Intent) -> Any:
    target = intent.project(document)
    stage = target.guiding_surface.layers[0].stage
    reads = revisions(target, skin_stages.policy("scp_guide").inputs(target))
    return stage.data, stage.attachment, reads


def structure(guide):
    from .skin_builder_configuration import decode

    config = decode(guide, "AVBD")
    return tuple((b.id, b.members, b.passes, b.groups, b.chains) for b in config.batches if b.members)


def blocked_restart(doc):
    rows = doc.guiding_surface.layers
    for i, row in enumerate(rows[1:], 1):
        if row.enclosure and row.predecessor != rows[i-1].id:
            return any(r.transported for r in rows[:i])
    return False


class Pipeline:
    fit_only = False
    fit_samples: Any = None

    @cached_property
    def rigidrbf_bindings(self):
        from .guide_rigidrbf import Bindings

        return Bindings()

    @cached_property
    def follow_plans(self):
        from .guide_follow_plans import Plans

        return Plans()

    def __init__(self, session: Any) -> None:
        self.session, self.epoch = session, 0
        self.armed = self.desired = self.transition = self.manual = False
        self.handoff = False
        self.dirty = True
        self.pending_config: Any = None
        self.clear_failure()
        self.repair = ""
        self.attempted_repairs: set[str] = set()
        self.repair_key: Any = None
        self.last_key = anatomy_key(session.document)
        self.before = session.document
        self.previous_jobs: set[str] = set()
        self.observed_inputs = skin_state_inputs.key(session.document)

    def clear_failure(self) -> None:
        self.reason = self.failed_stage = ""
        self.retry_intent: skin_job_intents.Intent | None = None
        self.failed_inputs: Any = None

    def refresh_failure(self) -> None:
        if self.failed_stage != "scp_guide":
            return
        intent = self.retry_intent
        if intent is None or self.failed_inputs != guide_inputs(self.session.document, intent):
            self.clear_failure()

    def changed(self) -> None:
        current = skin_state_inputs.key(self.session.document)
        self.dirty |= current != self.observed_inputs
        self.observed_inputs = current
        self.refresh_failure()

    def begin(self) -> None:
        self.before = self.session.document
        self.previous_jobs = {job.id for job in self.session.scheduler.active_jobs}

    def committed(self) -> None:
        if self.session._editing.key:
            return
        current = self.session.document
        self.structural_edits(current)
        if current.guiding_surface.reconciliation != self.before.guiding_surface.reconciliation:
            self.restored()
        changed = anatomy_key(current) != anatomy_key(self.before)
        self.armed |= changed or self.new_source_work()
        self.desired |= changed
        self.dirty |= changed
        if not self.manual:
            self.committed_target(current)
        self.manual = False
        self.synchronize()

    def structural_edits(self, current):
        guide = current.guiding_surface
        previous = self.before.guiding_surface
        from anthroforge.core.guide_passes import signature

        lost = lost_scp_mirrors(self.before, current)
        regrouped = signature(guide) != signature(previous)
        batches = structure(guide) != structure(previous) and not lost
        if not (batches or regrouped or lost):
            return
        self.invalidate()
        self.pending_config = guide.draft_settings.configuration() if batches or regrouped else None
        self.armed = self.desired = self.dirty = True
        self.clear_failure()

    def new_source_work(self) -> bool:
        return any(
            j.id not in self.previous_jobs and j.writes and j.kind not in KINDS
            for j in self.session.scheduler.active_jobs
        )

    def committed_target(self, current: Any) -> None:
        if current.guiding_surface.draft_settings.backend != self.before.guiding_surface.draft_settings.backend:
            self.invalidate()
            self.pending_config = current.guiding_surface.draft_settings.configuration()
            self.repair, self.desired, self.armed = "envelope", True, True
        if current.skin.update_mode != self.before.skin.update_mode:
            self.handoff = current.skin.update_mode == "FINAL"
            if current.skin.update_mode == "DRAFT":
                self.invalidate()
            self.desired = self.transition = self.armed = True
        if current.skin.deformation_settings != self.before.skin.deformation_settings:
            self.desired |= current.skin.update_mode == "FINAL"

    def synchronize(self) -> None:
        session = self.session
        if session._editing.key or not self.dirty:
            return
        if session.history.before is not None and not self.live():
            return
        key = anatomy_key(session.document)
        self.desired |= self.armed and key != self.last_key
        self.last_key, self.dirty = key, False
        if self.desired and self.allowed() and not self.active():
            self.request()

    def live(self) -> bool:
        doc = self.session.document
        return bool(doc.skin.update_mode == "FINAL" and doc.update_mode == "LIVE")

    def allowed(self) -> bool:
        doc = self.session.document
        return self.transition or doc.update_mode != "MANUAL"

    def active(self) -> tuple[Any, ...]:
        return tuple(j for j in self.session.scheduler.active_jobs if j.active and j.kind in KINDS)

    def request(self) -> None:
        from . import guide_layers, guiding_surface

        config = self.pending_config or builders.automatic(self.session.document.guiding_surface)
        doc = builders.projected(self.session.document, config)
        resources = self.session.resources
        due = guiding_surface.skeletal_sources(doc) and not guiding_surface.current(doc, resources)
        step = guide_layers.next_step(doc, resources)
        if step and not step.enclosure and (not due or doc.guiding_surface.layers[0].prefix):
            guide_layers.request_peers(self, doc, config, step)
        elif due or (step and step.enclosure):
            if self.session.history.before is None:
                self.request_scp(doc, config)
        else:
            self.dispatch_output(doc, config)

    def dispatch_output(self, doc, config):
        from .guide_retirement import orphaned_vcp
        if orphaned_vcp(doc):
            self.reason = "Reassign or remove orphaned tissue before updating Final Skin."
            self.desired = False
            return
        self.request_output(doc, config)

    def request_output(self, doc: Any, config: Any) -> None:
        move = getattr(self.session, "guide_move", None)
        if move and move.active and doc.skin.update_mode == "FINAL":
            return
        state = self.session.skin_status.pipeline_inputs(config)
        planned = plan(doc.skin.update_mode, state, self.handoff)
        self.reason = planned.reason
        stage = planned.stage if planned.stage == "envelope" else self.repair or planned.stage
        if not self.ready(doc, state, stage):
            return
        if stage != "deformation" and self.session.history.before is not None:
            return
        if stage == self.repair:
            self.repair = ""
        self.dispatch(stage, config)

    def request_scp(self, document: Any, config: Any) -> None:
        from .guide_reconciliation import route

        decision = route(document, self.session.resources, fitting=self.fit_only)
        if decision.reason:
            self.reason = decision.reason
            self.desired = False
            return
        self.schedule_scp(document, config)

    def schedule_scp(self, document, config):
        from . import guiding_surface

        sources = guiding_surface.skeletal_sources(document)
        for source in sources:
            state = skin_assessment.source(document.object(source.owner), self.session.resources)
            if state.condition != Condition.READY:
                self.reason = state.reason
                self.desired = state.condition == Condition.WAITING
                return
        if reason := guiding_surface.seed_requirement(document, sources, self.session.resources):
            self.reason, self.desired = reason, False
            return
        self.dispatch("scp_guide", config)

    def ready(self, document: Any, state: Any, stage: str) -> bool:
        if state.sources.condition != Condition.READY or not stage:
            self.desired = state.sources.condition == Condition.WAITING
            return False
        if stage in ("envelope", "construction") and state.draft.condition == Condition.UNAVAILABLE:
            self.reason, self.desired = state.draft.reason, False
            return False
        required = skin_assessment.required(document, self.session.resources, stage)
        if required.condition != Condition.READY:
            self.reason = required.reason
            return False
        return True

    def dispatch(self, stage: str, config: Any) -> str:
        session = self.session
        if stage == "scp_guide" or stage.startswith("layer_"):
            document = builders.projected(session.document, config)
            waiting = skin_jobs.pending(document, skin_stages.policy(stage).inputs(document))
            if waiting:
                self.reason = "Waiting for " + ", ".join(document.object(key).name for key in waiting) + "."
                self.desired = True
                return ""
        if not stage.startswith("layer_") and stage not in ("scp_guide", "envelope"):
            self.handoff = False
        intent = self.dispatch_intent(stage, config)
        if stage == "deformation":
            return str(skin_update_tasks.request(session, interactive=self.live(), intent=intent))
        return str(skin_jobs.enqueue(session, stage, session.document.revision, intent))

    def dispatch_intent(self, stage, config):
        intent = skin_job_intents.capture(self.session, stage, True, config)
        retry = self.retry_intent
        if retry and self.pending_config == retry.configuration and stage == self.failed_stage:
            return replace(intent, contact_cache_slots=retry.contact_cache_slots)
        return intent

    def completed(self, job: Any, intent: Any, state: str) -> None:
        self.dirty = True
        if intent.epoch != self.epoch:
            return
        if state in ("failed", "cancelled"):
            self.failed(job, intent)
        elif state == "succeeded":
            if not job.key.startswith("skin-layer_"):
                self.pending_config = None
            self.clear_failure()
            self.desired = intent.automatic or job.key == "skin-scp_guide" or job.key.startswith("skin-layer_")
            if self.session.document.skin.update_mode == "DRAFT" or job.kind not in ("skin_scp_guide", "skin_envelope"):
                self.transition = False
            self.synchronize()

    def failed(self, job: Any, intent: Any) -> None:
        self.failed_stage = job.key.removeprefix("skin-")
        self.retry_intent = intent
        self.pending_config = None
        previous = anatomy_key(job.snapshot) if job.snapshot else self.last_key
        self.desired = previous != anatomy_key(self.session.document)
        self.transition = False
        self.reason = job.error or "Skin operation cancelled."
        if self.failed_stage == "scp_guide":
            self.failed_inputs = guide_inputs(job.snapshot or self.session.document, intent)
            self.refresh_failure()

    def explicit(self, stage: str) -> None:
        self.invalidate()
        self.handoff = False
        self.manual, self.armed = True, True
        self.desired = self.transition = False
        if not stage.startswith("layer_") and stage not in ("scp_guide", "envelope"):
            skin = self.session.document.skin
            self.session.replace_document(skin=replace(skin, update_mode="FINAL"))

    def retry(self) -> str:
        self.invalidate()
        current = builders.automatic(self.session.document.guiding_surface)
        self.pending_config = self.retry_intent.configuration if self.retry_intent else current
        self.repair = self.failed_stage
        self.desired = self.transition = self.armed = self.dirty = True
        self.request()
        return next((j.id for j in self.active()), "")

    def evaluate(self) -> str:
        self.desired = self.transition = self.armed = self.dirty = True
        skin = self.session.document.skin
        if skin.update_mode == "FINAL" and skin.reference:
            self.repair = "deformation"
        if not self.active():
            self.request()
        return next((j.id for j in self.active()), "")

    def resume(self, stage: str, configuration: Any) -> None:
        self.pending_config, self.repair = configuration, stage
        self.desired = self.armed = self.dirty = True
        self.synchronize()

    def invalidate(self) -> None:
        self.epoch += 1
        self.attempted_repairs.clear()
        for job in self.active():
            self.session.scheduler.cancel_job(job.id, obsolete=True, reason="skin_target_changed")

    def require_repair(self, stage: str, reason: str) -> None:
        if stage not in ("construction", "reference"):
            raise ValueError("Unsupported skin prerequisite repair stage: " + stage)
        key = anatomy_key(self.session.document), self.session.document.skin.deformation_settings
        if key != self.repair_key:
            self.attempted_repairs.clear()
        self.repair_key = key
        if stage in self.attempted_repairs:
            raise ValueError("Skin prerequisite repair made no progress: " + reason)
        self.attempted_repairs.add(stage)
        self.repair, self.reason = stage, reason

    def restored(self) -> None:
        self.invalidate()
        self.refresh_failure()
        self.handoff = False
        self.pending_config, self.repair = None, ""
        self.last_key = anatomy_key(self.session.document)
        self.armed = self.desired = self.dirty = True
        self.transition = False

    def close(self) -> None:
        self.fit_samples = None
        self.__dict__.pop("follow_plans", None)
        self.__dict__.pop("rigidrbf_bindings", None)
        self.epoch += 1
        self.desired = self.armed = False
