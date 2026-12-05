import subprocess
import sys
from types import SimpleNamespace

import numpy as np
import pytest

from anthroforge.application import guide_landmarks
from anthroforge.application.vcp_mirror_construction import Construction
from anthroforge.avbd_runtime import mirror_pairs, process_observation
from anthroforge.core.guide_landmarks import GuideLandmark
from anthroforge.core.mirroring import MirrorRule


def row(owner, instance="", route="follow", **settings):
    return dict(
        source=dict(owner=owner, instance=instance, kind="SCP"), route=route, settings=settings
    )


def test_only_adjacent_follow_counterparts_share_a_boundary():
    bones = [
        row("root"),
        row("a"),
        row("a", "r"),
        row("b"),
        row("c", "r"),
        row("d", route="region"),
        row("d", "r", "region"),
        row("e"),
        row("e", "r", x=1),
    ]
    assert list(mirror_pairs.groups(bones)) == [(0,), (1, 2), (3,), (4,), (5,), (6,), (7,), (8,)]
    assert list(mirror_pairs.groups([row("root"), row("root", "r")])) == [(0,), (1,)]


@pytest.mark.parametrize("result", [0, 9])
def test_helper_exit_before_memory_sample_keeps_native_status(result):
    def disappeared(process, timeout):
        raise ProcessLookupError()

    with subprocess.Popen([sys.executable, "-c", f"raise SystemExit({result})"]) as process:
        assert process_observation.observer(disappeared, ProcessLookupError)(process, 10) == 0
        assert process.returncode == result


def test_shifted_plane_projects_to_the_authored_layer_triangle(session, monkeypatch):
    points = [[-2, -2, 1], [4, -2, 1], [-2, 4, 1]]
    mesh = session.engine.create_mesh(points, [0, 1, 2], [0, 3])
    hit = GuideLandmark("upper", (0, 1, 2), (0.25, 0.5, 0.25), (1.0, -0.5, 1.0), layer="raised")
    stage = SimpleNamespace(asset="upper", data="")
    doc = SimpleNamespace(
        guiding_surface=SimpleNamespace(layer=lambda layer: SimpleNamespace(stage=stage))
    )
    resources = SimpleNamespace(skin={}, snapshot=lambda: SimpleNamespace(meshes={}, skin={}))
    monkeypatch.setattr(guide_landmarks, "mesh", lambda d, r, layer: (stage.asset, mesh))
    context = Construction(session.engine, doc, resources, MirrorRule("plane", axis="Z", shift=0.25), 0, None)
    mapped = context.mapped(hit)
    assert mapped.asset == "upper" and mapped.layer == "raised"
    np.testing.assert_allclose(mapped.position, hit.position)
    assert context.mapped(hit) is mapped


def test_reflected_guided_loft_keeps_its_inflation_side(session):
    from tests.guided_synthetic import tissues

    ids = tissues(session, stop="rail2a")
    tissue = session.document.object(ids["tissue1"])
    context = Construction(session.engine, session.document, session.resources, MirrorRule("r"), 0)
    counterpart = context.build(tissue)
    signs = [
        inflation_side(res, obj)
        for res, obj in ((session.resources, tissue), (context.resources, counterpart))
    ]
    assert min(abs(v) for v in signs) > 1e-6
    assert signs[0] * signs[1] > 0


def inflation_side(resources, item):
    from anthroforge.native import tissue_domain

    mesh = resources.meshes[item.final_result.asset].mesh
    base = resources.meshes[item.base_result.asset].mesh.array(0)
    samples = tissue_domain.base_samples(mesh, base, 0)
    return np.mean(mesh.array(0)[:, 2] - samples[:, 2])
