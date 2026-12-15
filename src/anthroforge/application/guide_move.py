"""Coordinate provisional layer moves while the committed project remains saveable."""

from dataclasses import fields, replace
from functools import partial
from typing import Any

from anthroforge.core import guide_support
from anthroforge.core.jobs import Job, ObsoleteInputs
from anthroforge.native.mesh import NativeCancellation

from . import guide_layer_edits, guide_layers, guide_move_candidate


class GuideMove:
    def __init__(self, session: Any):
        self.session = session
        self.job = self.phase = self.error = ""
        self.working = self.preview = self.baseline = None

    @property
    def active(self) -> bool:
        return self.baseline is not None

    def begin(self, target: str, checkpoint: str) -> str:
        layer = checkpoint
        guide_layers.require_hit(self.session, layer)
        if self.active:
            raise ValueError("Finish or cancel the current move.")
        doc = self.session.document
        if any(target in o.objects for o in doc.guiding_surface.orphans):
            raise ValueError("Use guide.orphan.preview to repair detached tissue.")
        guide_layer_edits.sources(doc, target)
        if guide_support.support(doc, doc.object(target)) == layer:
            raise ValueError("Choose a different destination checkpoint.")
        self.baseline = doc
        run = partial(guide_move_candidate.prepare, self.session.engine, self.session.preferences.value,
                      self.session.profiler, target, layer)
        return self.submit("rebuilding", run, self.destination_ready)

    def destination_ready(self, candidate: Any) -> None:
        self.require_current()
        self.working, self.phase = candidate, "awaiting_place"

    def require_current(self) -> None:
        before, doc = self.baseline, self.session.document
        if not before or before.id != doc.id or before.objects != doc.objects or before.entities != doc.entities:
            raise ObsoleteInputs("The anatomy changed during the move. Cancel and start the move again.")
        if (before.guiding_surface.layers, before.mirror_rules, before.controls, before.guiding_surface.draft_settings) != (
                doc.guiding_surface.layers, doc.mirror_rules, doc.controls, doc.guiding_surface.draft_settings):
            raise ObsoleteInputs("The supporting layers changed during the move.")

    def place(self, corrections: Any = None) -> str:
        self.require_current()
        if not self.working or self.phase not in ("awaiting_place", "review", "placement_failed"):
            raise ValueError("Wait for the destination layer before choosing Place.")
        self.preview = None
        run = partial(placement, self.working, corrections or {})
        return self.submit("placing", run, self.placement_ready)

    def placement_ready(self, candidate: Any) -> None:
        self.require_current()
        self.preview, self.phase = candidate, "review"

    def capture(self, document: Any) -> Any:
        self.require_current()
        return document, self.session.resources.snapshot()

    def submit(self, phase: str, run: Any, publish: Any) -> str:
        self.phase, self.error = phase, ""
        job = Job("Prepare guide layer move", frozenset(), self.capture, run, publish, kind="guide_move", writes=False)
        job.cancel = NativeCancellation(self.session.engine)
        job.cleanup = partial(self.finished, job)
        self.job = job.id
        return self.session.scheduler.submit(job)

    def finished(self, job: Any, state: str) -> None:
        if self.job == job.id and state != "succeeded":
            self.phase = "placement_failed" if self.working else "failed"
            self.error = job.error

    def status(self) -> dict[str, Any]:
        item = self.preview or self.working
        return dict(phase=self.phase or "idle", error=self.error, job=self.job,
                    destination=item.destination if item else "", target=item.target if item else "",
                    landmarks=item.positions if item else {},
                    names={k: item.context.document.object(k).name for k in item.positions} if item else {})

    def commit(self) -> None:
        self.require_current()
        if not self.preview or self.phase != "review":
            raise ValueError("Review a valid placement before confirming the move.")
        session, context = self.session, self.preview.context
        for field in fields(context.resources):
            getattr(session.resources, field.name).update(getattr(context.resources, field.name))
        guide = replace(context.document.guiding_surface, active=session.document.guiding_surface.active)
        session.replace_document(objects=context.document.objects, guiding_surface=guide)
        self.reset()
        session.skin_pipeline.evaluate()

    def reset(self) -> None:
        self.working = self.preview = self.baseline = None
        self.job = self.phase = self.error = ""

    def cancel(self) -> None:
        if self.job:
            self.session.scheduler.cancel_job(self.job, obsolete=True)
        self.reset()


def placement(prepared: Any, corrections: Any, capture: Any, cancel: Any) -> Any:
    return guide_move_candidate.place(prepared, corrections, cancel)
