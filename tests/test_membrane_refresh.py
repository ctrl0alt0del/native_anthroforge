"""Regression coverage for whole-project refresh and targeted displacement retry."""

from dataclasses import replace

import pytest

from anthroforge.application import guide_instances, guide_layers, skin_job_intents, skin_jobs
from anthroforge.core.guiding_surface import GuideCheckpoint
from anthroforge.core.results import ReadRevision
from tests.graph_fixtures import add_graph, bend
from tests.test_membrane_inflation_workflow import strip as strip


def test_project_refresh_preserves_ready_skeleton_and_updates_manual_tissue(session, strip):
    _, target = strip
    session.command("update_mode", mode="MANUAL")
    skeleton = [item.result for item in session.document.entities]
    session.command("tissue.inflation", target=target, changes=dict(mode="MEDIAL_SPOKES"))
    session.command("evaluate")
    session.wait(60)
    assert [item.result for item in session.document.entities] == skeleton
    tissue = session.document.object(target)
    assert tissue.final_result.status == "ready"
    assert tissue.final_material.parts[0].a.inflation.mode == "MEDIAL_SPOKES"
    assert not session.document.guiding_surface.orphans
    assert not session.scheduler.errors


def test_repeat_manual_refresh_keeps_the_accepted_displacement_current(session, strip):
    source, target = strip
    session.command("update_mode", mode="MANUAL")
    guide = session.document.guiding_surface
    layer = next(r.id for r in guide.layers if not r.enclosure)
    assert guide_layers.current(session.document, session.resources, layer)
    before = [session.document.object(k) for k in (source, target)]
    session.command("evaluate")
    session.wait(60)
    assert session.document.object(source).result == before[0].result
    assert session.document.object(target).rest_result == before[1].rest_result
    assert guide_layers.current(session.document, session.resources, layer)
    assert not session.scheduler.errors


def test_global_refresh_rebuilds_a_pending_skeletal_edit(session):
    target = add_graph(session)
    before = session.document.entity(target).result
    session.command("update_mode", mode="MANUAL")
    bend(session, target)
    session.command("evaluate")
    session.wait(10)
    item = session.document.entity(target)
    assert item.result.status == "ready"
    assert item.result.authored_revision == item.construction_revision
    assert item.result.revision > before.revision


def test_explicit_target_rebuilds_even_when_current(session):
    target = add_graph(session)
    before = session.document.entity(target).result
    session.command("evaluate", entities=[target])
    session.wait(10)
    result = session.document.entity(target).result
    assert result.status == "ready"
    assert result.revision > before.revision


def test_matched_enclosures_refresh_their_reads_without_recertifying_tissue():
    first = GuideCheckpoint("head", kind="BATCH", prefix="a")
    tissue = GuideCheckpoint("raised", predecessor=first.id)
    last = GuideCheckpoint("tail", kind="BATCH", prefix="b", predecessor=tissue.id)
    chain = (first, tissue, last)
    reused = [guide_instances.Snapshot(row, None, None, None) for row in chain]
    reads = (ReadRevision("bone", "geometry", 1, 2),)
    installed = guide_instances.installed(reused, reads, 3)
    assert installed[0].stage.inputs == installed[2].stage.inputs == reads
    assert installed[1] is tissue
    assert [row.id for row in installed] == [row.id for row in chain]


def displacement_retry(session):
    guide = session.document.guiding_surface
    stage = next(r.output for r in guide.layers if not r.enclosure)
    intent = skin_job_intents.capture(session, stage, automatic=True)
    return skin_jobs.retry_callback(session, stage, session.document.revision, intent)


def test_retry_with_stale_parent_refuses_without_retiring_the_guide(session, strip):
    retry = displacement_retry(session)
    guide = session.document.guiding_surface
    parent, *rest = guide.layers
    stale = replace(parent, stage=replace(parent.stage, status="failed"))
    session.replace_document(guiding_surface=replace(guide, layers=(stale, *rest)))
    before = session.document
    with pytest.raises(ValueError, match="preceding checkpoint"):
        retry()
    assert session.document is before
    assert not session.skin_pipeline.active()


def test_retry_schedules_only_the_requested_displacement(session, strip):
    retry = displacement_retry(session)
    layer = session.document.guiding_surface.layers[1]
    ident = retry()
    job = next(job for job in session.scheduler.jobs if job.id == ident)
    assert job.key == "skin-" + layer.output
    session.wait(45)
    assert job.state == "succeeded", job.error
    support = session.document.guiding_surface.layers[0]
    assert guide_layers.current(session.document, session.resources, support.id)
    assert not session.document.guiding_surface.orphans
