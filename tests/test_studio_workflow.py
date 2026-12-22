"""Small deterministic checks independent of the private six-checkpoint fixture."""
from dataclasses import replace
from types import SimpleNamespace as Record

import numpy as np
import pytest

from anthroforge.application import guide_queue, membrane_attachments
from anthroforge.application.studio import fill, recovery, service, transaction, workflow
from anthroforge.core.attachment_pairs import AttachmentPair
from anthroforge.core.guide_construction import (
    Construction,
    GuideAction,
    GuideConstructionPlan,
    GuideConstructionQueue,
    GuidePass,
)
from anthroforge.core.guiding_surface import GuidingSurface


def config(i=0):
    return dict(groups=[dict(sources=["r2","r1"]),dict(sources=["arm"])],
                links=[dict(enabled=True,sections=[dict(position=.3+i*.1,width=1,depth=1,offset=[0,0,0])])])


def test_one_shared_fill_before_four_peers():
    guide = GuidingSurface()
    for i in range(4):
        guide, row = fill.requested(guide, "root", config(i))
    guide = guide.with_successor(row.id)
    for i in range(4):
        request = config(i)
        request["groups"][0]["sources"].reverse()
        same, reused = fill.requested(guide, row.id, request)
        assert same is guide and reused == row and guide.with_successor(reused.id) is guide
    assert len(row.fills) == 4 and len(guide.layers) == 3


def test_fill_does_not_consume_a_second_skeletal_pass():
    bones = GuideAction("batch", Construction.BATCH, GuidePass(("arm","r1","r2")))
    bridge = guide_queue.insertion("shoulder", ["r1","arm"], True)
    peers = guide_queue.displacement("extended", ["a","b","c","d"])
    queue = GuideConstructionQueue(GuideConstructionPlan((bones, bridge, peers)))
    queue = queue.accepted("batch", bones.payload.members)
    steps = [dict(after="batch",support="shoulder",instance="extended",physical=3,
                  members=bridge.payload.members,fill=True),
             dict(after="batch",support="extended",instance="outer",physical=3,
                  members=peers.payload.members)]
    result = guide_queue.accept_displacements(queue,dict(displacements=steps),"batch")
    assert result.next_action is None and result.physical == 3
    steps[1]["support"] = "wrong"
    with pytest.raises(ValueError, match="predecessor"):
        guide_queue.accept_displacements(queue,dict(displacements=steps),"batch")


def test_reject_painted_contributors_and_future_scp():
    bad = config()
    bad["groups"][0]["paint"] = [1, 2, 3]
    with pytest.raises(ValueError, match="SCP"):
        fill.canonical(bad)
    bones = GuideAction("batch", Construction.BATCH, GuidePass(("arm",)))
    span = guide_queue.insertion("arm", ["arm","future"], True)
    with pytest.raises(ValueError, match="earlier"):
        GuideConstructionPlan((bones, span))


def test_count_all_regions_before_area_selection():
    rows = [Record(region=Record(rows=[[]]*i),preview=object(),error="") for i in [2,2,1]]
    draft = Record(result=rows,selected=(0,))
    with pytest.raises(ValueError,match="3 footprints and 2 openings"):
        transaction.automatic(draft)
    draft.result = []
    with pytest.raises(ValueError,match="0 footprints"):
        transaction.automatic(draft)


def test_reuse_skips_direction_fit_and_support(monkeypatch):
    calls = []
    monkeypatch.setattr(workflow,"advance",lambda i,*_:calls.append(workflow.STEPS[i]) or {})
    stage = Record(fork=lambda:stage)
    before = dict(directions={"mode":"Shared"},fill=config(),morphology={"gain":1})
    first = workflow.calculate(stage,None,before,"review",[],None)
    calls.clear()
    after = dict(before,morphology={"gain":.7})
    workflow.calculate(stage,None,after,"review",first,None)
    assert calls == ["customize","review"]


def test_axis_reverses_and_transports_under_shear():
    v = np.array([[0.,0,0],[1.,0,0],[1.,1,0],[0.,1,0]])
    f = np.array([[0,1,2],[0,2,3]])
    pair = AttachmentPair("p",(0,3),(1,2),"one")
    reverse = replace(pair,origin=pair.insertion,insertion=pair.origin)
    c = membrane_attachments.solve(v,f,[pair])
    np.testing.assert_allclose(c,-membrane_attachments.solve(v,f,[reverse]),atol=1e-10)
    matrix = np.array([[2.,1,0],[0.,1,0],[0.,0,1]])
    field = Record(coordinates=c)
    mask, axes = membrane_attachments.transported(field,v@matrix,f)
    assert mask.all()
    np.testing.assert_allclose(axes,np.tile([2.,1,0],(2,1))/np.sqrt(5),atol=1e-10)
    with pytest.raises(ValueError,match="Collapsed"):
        membrane_attachments.transported(field,v*0,f)


def test_replay_cannot_overwrite_manual_edits():
    previous = Record(construction_revision=4)
    edited = Record(construction_revision=5)
    with pytest.raises(ValueError,match="outline"):
        recovery.require_compatible(edited,None,previous,None,{})
    with pytest.raises(ValueError,match="discard"):
        recovery.require_compatible(previous,Record(placement=1),previous,Record(placement=2),{})


def test_late_and_cancelled_jobs_cannot_publish():
    context = Record(document=object(),scheduler=Record(registry=Record(active={},by_id={})))
    studio = service.Studio(context)
    studio.before = context.document
    studio.job = "request"
    context.document = object()
    with pytest.raises(service.ObsoleteInputs):
        studio.receive("request",[])
    studio.cancel()
    with pytest.raises(ValueError,match="Review"):
        studio.accept_fill("request")
    with pytest.raises(ValueError,match="Review"):
        studio.create("request")
