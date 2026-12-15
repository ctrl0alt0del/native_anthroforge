from dataclasses import asdict

import pytest

from anthroforge.application.guide_queue import compile_plan, displacement
from anthroforge.avbd_runtime.build_tree import BuildNode, Patch, PROTOCOL
from anthroforge.core.guide_construction import Construction, GuideConstructionQueue


def recipe():
    nodes = [BuildNode("torso", "", (Patch((0,)),)),
             BuildNode("ribs", "torso", (Patch((1, 2)),), False),
             BuildNode("arm", "torso", (Patch((3,)),))]
    bones = [dict(id=k) for k in ("spine", "rib1", "rib2", "arm")]
    return dict(protocol=PROTOCOL, bones=bones, operations=[asdict(n) for n in nodes])


def test_one_barrier_per_peer_set_without_consuming_scp_slots():
    tissue = displacement("concrete", ["serratus", "peer"])
    plan = compile_plan(recipe(), {"ribs": (tissue,)})
    assert [a.type for a in plan.actions] == [Construction.FOLLOW, Construction.HULL,
                                            Construction.DISPLACEMENT, Construction.FOLLOW]
    queue = GuideConstructionQueue(plan)
    queue = queue.accepted("torso", ("spine",)).accepted("ribs", ("rib1", "rib2"))
    with pytest.raises(ValueError, match="Incomplete"):
        queue.accepted(tissue.key, ["peer"])
    assert queue.next_action == tissue
    queue = queue.accepted(tissue.key, ("peer", "serratus"))
    assert queue.physical == 3
    assert queue.accepted("arm", ("arm",)).next_action is None


def test_multiple_displacements_and_invalid_memberships():
    first = displacement("r1", ["one"])
    second = displacement("r2", ["two"])
    plan = compile_plan(recipe(), {"ribs": (first, second)})
    assert sum(a.physical_count for a in plan.actions) == 4
    with pytest.raises(ValueError, match="Duplicate"):
        compile_plan(recipe(), {"ribs": (first, displacement("r2", ["one"]))})
    with pytest.raises(ValueError, match="lost"):
        compile_plan(recipe(), {"missing": (first,)})
    with pytest.raises(ValueError, match="Repeated"):
        compile_plan(recipe(), {"arm": (first, first)})
