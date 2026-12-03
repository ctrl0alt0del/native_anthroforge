"""Skeleton update lifecycle composes the existing pinned-project preparation runtime."""

from dataclasses import asdict
from functools import partial
from time import monotonic, sleep
from typing import Any
from uuid import uuid4

from anthroforge.core.jobs import ObsoleteInputs
from anthroforge.core.scheduling import Workload
from anthroforge.native.mesh import NativeCancellation

from . import assembly_manifest, skeleton_control_review, skeleton_matching, skeleton_preparation
from .assembly_runtime import Assembly, State


class SkeletonUpdate:
    def __init__(self, session: Any) -> None:
        self.session = session
        self.runtime = Assembly(session)
        self.inventory_key: Any = None
        self.inventory_rows: list[dict[str, Any]] = []
        self.validated: Any = None

    def inspect(self, path: str) -> dict[str, Any]:
        self.runtime.inspect(path)
        return self.status()

    def prepare(self, source: str, matches: Any = None, **options: Any) -> dict[str, Any]:
        runtime = self.runtime
        if source != runtime.source.token or runtime.source.state != "ready":
            raise ValueError("Inspect a replacement project before preparing an update.")
        runtime.cancel_preparation()
        value = State(str(uuid4()), state="preparing", document=runtime.source.document)
        runtime.preparation = value
        self.submit(value, self.worker(dict(options, matches=matches or {})))
        return self.status()

    def worker(self, options: Any) -> Any:
        return partial(
            skeleton_preparation.prepare,
            self.runtime.source.source,
            options,
            self.session.engine,
            self.session.profiler,
        )

    def submit(self, value: State, worker: Any) -> None:
        from .assembly_runtime import completed

        job = self.runtime.job(value, worker, "skeleton_prepare")
        job.label = "Compare replacement skeleton and dependent anatomy"
        job.prepare = self.capture
        job.workload = self.workload
        job.cancel = NativeCancellation(self.session.engine)
        job.cleanup = partial(completed, value, job)
        value.job = job.id
        self.session.scheduler.submit(job)

    def capture(self, document: Any) -> Any:
        return document, self.session.resources.snapshot(), self.session.preferences.value

    def workload(self, document: Any) -> Workload:
        from anthroforge.core.results import geometry_asset

        assets = self.session.assets
        keys = {geometry_asset(r) for r in document.registry.records.values()}
        triangles = sum(assets[k].mesh.counts[1] for k in keys if k in assets)
        return Workload(
            entities=len(document.entities), affected=len(document.objects), triangles=triangles
        )

    def ready(self, token: str) -> Any:
        return self.runtime.ready(token)

    def cancel(self) -> None:
        self.runtime.cancel()

    def status(self, wait: bool = False, timeout: float = 300.0) -> dict[str, Any]:
        if wait:
            self.wait(timeout)
        self.validate()
        return describe(self)

    def validate(self) -> None:
        state, document = self.runtime.preparation, self.session.document
        stamp = (id(state.candidate), id(document))
        if state.state != "ready" or stamp == self.validated:
            return
        self.validated = stamp
        try:
            state.candidate.reads.require(document)
        except ObsoleteInputs as error:
            state.state, state.error = "stale", str(error)

    def wait(self, timeout: float) -> None:
        deadline = monotonic() + timeout
        while any(
            v.state in ("loading", "preparing")
            for v in (self.runtime.source, self.runtime.preparation)
        ):
            self.session.scheduler.tick()
            if monotonic() >= deadline:
                raise TimeoutError("Skeleton update preparation is still running.")
            sleep(0.002)


def describe(service: SkeletonUpdate) -> dict[str, Any]:
    source, state = service.runtime.source, service.runtime.preparation
    result = dict(
        source=source.token,
        source_state=source.state,
        source_error=source.error,
        token=state.token,
        state=state.state,
        error=state.error,
        job_id=state.job or source.job,
        inventory=inventory(service),
        **details(state.candidate),
    )
    result["ready"] = state.state == "ready" and bool(result.get("ready"))
    return result


def inventory(service: SkeletonUpdate) -> Any:
    source = service.runtime.source.source
    key = (id(source), service.session.document.entities, service.session.document.imports)
    if key != service.inventory_key:
        service.inventory_key = key
        service.inventory_rows = (
            skeleton_matching.inventory(assembly_manifest.skeleton_inventory(source), service.session.document)
            if source else []
        )
    return service.inventory_rows


def details(candidate: Any) -> dict[str, Any]:
    if candidate is None:
        return {}
    return dict(
        ready=candidate.ready,
        findings=[asdict(v) for v in candidate.findings],
        changes=[asdict(v) for v in candidate.changes],
        evidence=candidate.evidence,
        comparison=candidate.comparison,
        skin=candidate.skin,
        identities=candidate.identities,
        mappings=candidate.mappings,
        required=candidate.required,
        controls=skeleton_control_review.rows(candidate.baseline),
    )
