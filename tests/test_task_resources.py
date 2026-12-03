from dataclasses import replace
from threading import Event

import pytest

from anthroforge.application.coordinator import TaskCoordinator
from anthroforge.application.task_resources import Admission
from anthroforge.application.task_schedulers import MeasuredTaskScheduler, SkinEnvelopeTaskScheduler
from anthroforge.core.document import Document
from anthroforge.core.scheduling import ResourceDemand, Schedule, Workload
from tests.test_scheduler import controlled, pump
from tests.test_task_coordination import attachment_job


class ResourceScheduler(MeasuredTaskScheduler):
    def plan(self, workload, interactive):
        return Schedule(resources=ResourceDemand(workload.candidates, workload.bytes))


@pytest.fixture
def setup():
    state, published = [Document()], []
    coordinator = TaskCoordinator(lambda: state[0])
    coordinator.admission = Admission(lambda: 4, lambda: 1000)
    coordinator.task_schedulers["generic"] = ResourceScheduler()
    yield coordinator, state, published
    coordinator.close()


def job(setup, name, threads=1, memory=0):
    coordinator, _, published = setup
    gate = Event()
    request = controlled(name, name, gate, published)
    request.workload = lambda doc: Workload(candidates=threads, bytes=memory)
    coordinator.submit(request)
    return request, gate


@pytest.mark.parametrize("threads,memory", [(4, 0), (0, 0), (1, 1200)])
def test_large_work_runs_alone_without_resource_rejection(setup, threads, memory):
    coordinator, state, published = setup
    first, gate = job(setup, "first", threads, memory)
    second, done = job(setup, "second")
    coordinator.tick()
    assert first.snapshot is not None and second.snapshot is None
    assert second.scheduling_details()["reason"].startswith("Waiting for")
    state[0] = replace(state[0], revision=7)
    gate.set()
    pump(coordinator, lambda: second.snapshot is not None)
    assert second.snapshot.revision == 7 and not second.execution_reason
    done.set()
    coordinator.wait(3)
    assert published == [0, 7] and not coordinator.errors


def test_available_capacity_runs_independent_jobs_together(setup):
    coordinator, _, _ = setup
    first, a = job(setup, "first", 2, 400)
    second, b = job(setup, "second", 2, 400)
    coordinator.tick()
    assert first.snapshot is not None and second.snapshot is not None
    a.set()
    b.set()
    coordinator.wait(3)


def test_waiting_job_can_be_cancelled_without_input_capture(setup):
    coordinator, _, _ = setup
    first, release = job(setup, "first", 0)
    second, _ = job(setup, "second")
    coordinator.tick()
    coordinator.cancel_job(second.id)
    assert second.snapshot is None and second.state == "cancelled"
    coordinator.cancel_job(first.id)
    coordinator.wait(3)
    third, done = job(setup, "third", 4)
    coordinator.tick()
    assert third.snapshot is not None
    done.set()


def test_reassessment_precedes_resource_admission_and_capture(setup):
    coordinator, state, _ = setup
    first, a = job(setup, "first", 2)
    second, b = job(setup, "second", 1)
    second.workload = lambda doc: Workload(candidates=1 if doc.revision == 0 else 4)
    state[0] = replace(state[0], revision=1)
    coordinator.tick()
    assert first.snapshot is not None and second.snapshot is None
    assert second.assessment.schedule.resources.threads == 4
    a.set()
    b.set()
    coordinator.wait(3)
    assert second.dispatch_revision == 1


def test_bounded_inline_edit_remains_available_during_heavy_work(setup):
    coordinator, _, published = setup
    _, release = job(setup, "heavy", 0)
    coordinator.tick()
    request = attachment_job(published, output="independent")
    coordinator.submit(request)
    assert request.execution == "inline" and request.state == "succeeded"
    release.set()


@pytest.mark.parametrize("threads,memory", [(-1, 0), (1, -1), (True, 0), (1.5, 0)])
def test_invalid_resource_estimates_are_rejected(threads, memory):
    with pytest.raises(ValueError):
        ResourceDemand(threads, memory)


def test_skin_envelope_reserves_its_native_team_before_input_capture(setup, monkeypatch):
    coordinator, _, _ = setup
    monkeypatch.setattr("anthroforge.application.worker_memory.budget", lambda: 0)
    coordinator.task_schedulers["skin_envelope"] = SkinEnvelopeTaskScheduler()
    running, release = job(setup, "running", 1)
    coordinator.tick()
    request = controlled("skin", "skin", Event(), [])
    request.kind = "skin_envelope"
    coordinator.submit(request)
    coordinator.tick()
    assert running.snapshot is not None and request.snapshot is None
    assert request.assessment.schedule.resources.threads == 4
    assert request.execution_reason == "Waiting for compute capacity"
    coordinator.cancel_job(request.id)
    release.set()


@pytest.mark.parametrize("cpus,capacity,workers", [(None, 1, 1), (1, 1, 1), (2, 1, 1), (24, 23, 4)])
def test_default_capacity_leaves_headroom_and_bounds_job_concurrency(
    monkeypatch, cpus, capacity, workers
):
    from anthroforge.application import task_resources

    monkeypatch.setattr(task_resources.os, "cpu_count", lambda: cpus)
    assert task_resources.compute_capacity() == capacity
    assert task_resources.default_workers() == workers


def test_final_skin_deformation_reserves_quality_kernel_team():
    from anthroforge.application.task_schedulers import SkinDeformationTaskScheduler

    plan = SkinDeformationTaskScheduler().plan(Workload(bytes=100), False)
    assert plan.resources == ResourceDemand(4, 300)


@pytest.mark.parametrize("builder,threads", [("FIELD", 4), ("AVBD", 0)])
def test_draft_claims_follow_captured_builder_not_pending_selection(session, monkeypatch, builder, threads):
    from anthroforge.application import skin_job_intents, skin_jobs
    from anthroforge.application.skin_builder_configuration import projected
    from anthroforge.core.skin_draft import configuration

    from dataclasses import replace
    from anthroforge.application.skin_builder_registry import BUILDERS

    monkeypatch.setitem(BUILDERS, "FIELD", replace(BUILDERS["AVBD"], worker_threads=4))
    intent = skin_job_intents.Intent(configuration(builder, {}), session.skin_pipeline.epoch)
    job = skin_jobs.make_job(session, "envelope", 0, intent)
    pending = "AVBD" if builder == "FIELD" else "FIELD"
    document = projected(session.document, configuration(pending, {}))
    workload = job.workload(document)
    assert SkinEnvelopeTaskScheduler().plan(workload, False).resources.threads == threads


def test_external_draft_waits_for_other_native_work(setup, monkeypatch):
    from anthroforge.application.skin_workloads import SkinWorkload

    coordinator, _, _ = setup
    coordinator.admission = Admission(lambda: 24, lambda: 10**12)
    coordinator.task_schedulers["skin_envelope"] = SkinEnvelopeTaskScheduler()
    monkeypatch.setattr("anthroforge.application.worker_memory.budget", lambda: 0)
    _, release = job(setup, "native")
    coordinator.tick()
    request, _ = job(setup, "external")
    request.kind, request.workload = "skin_envelope", lambda _: SkinWorkload(worker_threads=0)
    coordinator.tick()
    assert request.snapshot is None and request.execution_reason == "Waiting for compute capacity"
    coordinator.cancel_job(request.id)
    release.set()
