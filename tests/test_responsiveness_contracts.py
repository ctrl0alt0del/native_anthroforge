"""Deterministic admission, ownership, batching and shutdown regressions."""

from concurrent.futures import Future
from contextlib import closing
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np
import pytest

from anthroforge.application import context_saves, scheduling_context, skin_workloads
from anthroforge.application.coordinator import TaskCoordinator
from anthroforge.application.resources import Resources
from anthroforge.application.task_schedulers import SkinEnvelopeTaskScheduler
from anthroforge.core.document import Document
from anthroforge.core.jobs import Job
from anthroforge.core.painting import Brush, StrokeInput
from anthroforge.desktop.project_actions import queue_document
from anthroforge.native import attachment_plans, skin_fit_playback
from tests.test_autosave import service
from tests.test_task_coordination import attachment_job


def placeholder(kind, outputs):
    return Job(kind, frozenset(outputs), lambda d: d, lambda d, c: d, lambda d: None, kind=kind)


def finished_guides(queue):
    guide = placeholder("skin_scp_guide", ["guide"])
    guide.workload = lambda doc: skin_workloads.SkinWorkload(worker_threads=0)
    queue.submit(guide)
    queue.tick()
    guide.future.result(timeout=5)
    queue.can_publish = lambda job: job is not guide
    return guide


def test_finished_future_releases_cpu_but_keeps_output_until_adoption():
    with closing(TaskCoordinator(Document, workers=1)) as queue:
        guide = finished_guides(queue)
        preview = placeholder("skin_fit_preview", [])
        other = placeholder("generic", ["guide"])
        queue.submit(preview)
        queue.submit(other)
        queue.tick()
        assert guide.future.done() and guide.active
        assert preview.future is not None and other.future is None
        queue.can_publish = lambda job: True
        queue.wait(5)
        assert all(j.state == "succeeded" for j in (guide, preview, other))


def test_replacement_preflight_does_not_cancel_prior_jobs_or_arm_open(session):
    session.wait(5)
    ordinary = placeholder("generic", ["ordinary"])
    protected = placeholder("skin_scp_guide", ["protected"])
    protected.user_cancelable = False
    session.scheduler.submit(ordinary)
    session.scheduler.submit(protected)
    view = SimpleNamespace(pending_document=None)
    controller = SimpleNamespace(session=session, project_view=view)
    with pytest.raises(ValueError, match="cannot be cancelled"):
        queue_document(controller, "pending.anthroforge")
    assert view.pending_document is None and not session.waiting_save
    assert all(job.active and not job.cancel.is_set() for job in (ordinary, protected))


def test_clean_due_polls_skip_snapshots_but_preserve_next_edit(session, tmp_path):
    session.command("preferences.set", autosave_enabled=True)
    session.saved_revision = session.document.revision
    saver, now = service(session, tmp_path)
    now[0] = saver.due
    with patch.object(context_saves, "project", wraps=context_saves.project) as capture:
        for _ in range(4):
            saver.poll(session)
        capture.assert_not_called()
        session.command("scp.empty", name="Edited")
        saver.poll(session)
        session.wait(5)
        assert saver.last_revision == session.document.revision


def test_resource_versions_detach_on_both_sides_of_dispatch():
    live = Resources(evidence={"a": b"accepted"})
    snapshot = live.snapshot()
    assert snapshot.evidence._values is live.evidence._values
    initial = live.versions()
    snapshot.evidence.update({"a": b"working", "b": b"candidate"})
    assert live.versions() == initial and live.evidence == {"a": b"accepted"}
    delayed = live.snapshot()
    del live.evidence["a"]
    assert delayed.evidence["a"] == b"accepted"
    assert snapshot.evidence["a"] == b"working" and live.versions() != initial


def test_append_keeps_immutable_prefix_and_combined_limit():
    first = StrokeInput(Brush(), ()).appended([(0, 1)])
    current = first.appended([(2, 3), (4, 5)])
    assert current.samples.previous is first.samples
    assert current.samples.flatten() == ((0, 1), (2, 3), (4, 5))
    full = current.appended([(0, 0)] * 4093)
    with pytest.raises(ValueError, match="4,096"):
        full.appended([(1, 2)])
    with pytest.raises(ValueError, match="finite"):
        current.appended([(0, float("nan"))])
    assert first.samples.flatten() == ((0, 1),) and full.samples.count == 4096


@pytest.mark.parametrize("stage,operation,threads", [
    ("scp_guide", "build", 0), ("scp_guide", "transport", 4), ("envelope", "build", 1)
])
def test_resource_claim_follows_operation(session, stage, operation, threads):
    intent = SimpleNamespace(configuration=SimpleNamespace(builder="AVBD"), operation=operation)
    work = skin_workloads.for_job(session.resources, stage, intent, session.document)
    plan = SkinEnvelopeTaskScheduler().plan(work, False)
    assert plan.resources.threads == threads
    if stage == "envelope":
        assert plan.resources.memory_bytes == 0


def test_inline_execution_avoids_shared_gpu_plans_and_resets_scope(monkeypatch):
    monkeypatch.delenv("ANTHROFORGE_ATTACHMENT_BACKEND", raising=False)
    published = []
    job = attachment_job(published)
    job.execute = lambda doc, cancel: attachment_plans.inline_cpu.get()
    with closing(TaskCoordinator(Document)) as queue:
        queue.submit(job)
        assert published == [True]
        assert not attachment_plans.inline_cpu.get()
        monkeypatch.setenv("ANTHROFORGE_ATTACHMENT_BACKEND", "cuda")
        gpu = attachment_job(published)
        queue.submit(gpu)
        assert gpu.execution != "inline" and not queue.inline_budget.permits(gpu)


def test_shutdown_requests_cancellation_before_waiting_for_worker():
    with closing(TaskCoordinator(Document)) as queue:
        pending = Future()
        job = placeholder("generic", [])
        queue.submit(job)
        job.future = pending
        scheduling_context.begin_shutdown(queue)
        assert job.cancel.is_set() and not pending.done()
        with pytest.raises(RuntimeError, match="closing"):
            queue.submit(placeholder("generic", []))
        pending.set_result(None)
    assert job.state == "cancelled"


def test_playback_large_uneven_vertex_blocks_match_weighted_translation(session):
    rng = np.random.default_rng(22)
    vertices = rng.normal(size=(8193, 3))
    weights = rng.random((len(vertices), 7))
    weights /= weights.sum(axis=1, keepdims=True)
    bases = np.repeat(np.eye(4)[None], 7, axis=0)
    channels = np.zeros((2, 7, 10))
    channels[:, :, 3] = 1
    channels[:, :, 7:] = 1
    channels[1, :, :3] = rng.normal(size=(7, 3))
    data = dict(vertices=vertices, weights=weights, bases=bases, keys=[0, 1], channels=channels)
    actual = skin_fit_playback.evaluate(session.engine, data, 0.25)
    np.testing.assert_allclose(actual, vertices + 0.25 * weights @ channels[1, :, :3], atol=1e-12)


def test_surface_lookup_and_scrubbing_leave_refresh_to_the_controller_tick():
    from anthroforge.desktop.controller_actions import refresh_after

    published = []
    active = SimpleNamespace(active=True)
    controller = SimpleNamespace(numeric_edits=active, refresh=lambda: published.append(1))
    refresh_after(controller, "surface.source_ids")
    refresh_after(controller, "shortcut.set")
    assert not published
    active.active = False
    refresh_after(controller, "commit")
    assert published == [1]


def test_isolated_worker_caps_default_teams_but_respects_overrides(monkeypatch):
    from anthroforge.avbd_runtime import parallelism

    monkeypatch.setattr(parallelism.os, "cpu_count", lambda: 24)
    monkeypatch.setattr(parallelism.os, "environ", {"MKL_NUM_THREADS": "3"})
    parallelism.configure()
    assert parallelism.workers(8) == 8
    assert parallelism.os.environ["OPENBLAS_NUM_THREADS"] == "2"
    assert parallelism.os.environ["MKL_NUM_THREADS"] == "3"
    monkeypatch.setattr(parallelism.os, "cpu_count", lambda: 2)
    assert parallelism.workers(8) == 1
