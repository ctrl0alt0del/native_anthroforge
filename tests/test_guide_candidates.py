"""Packaging must stage the solver and its exact inputs together without editing the installed runtime."""

import json
from pathlib import Path
from zipfile import ZipFile

import pytest


@pytest.fixture
def guide(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "tools"))
    import guide_candidates as g

    base = tmp_path / "installed"
    (base / g.NATIVE).mkdir(parents=True)
    (base / g.NATIVE / g.SOLVER).write_bytes(b"original")
    with ZipFile(base / "avbd-sources.zip", "w") as z:
        z.writestr(f"avbd/{g.CUDA.as_posix()}/example.cuh", "old\n")
    manifest = dict(guide_runtime=1, revision="upstream", files=g.file_records(base))
    (base / "manifest.json").write_text(json.dumps(manifest))
    return g, base


def test_stage_rebuilds_once_and_keeps_installed_bundle(guide, monkeypatch, tmp_path):
    g, base = guide
    patch = tmp_path / "test.patch"
    src = f"{g.CUDA.as_posix()}/example.cuh"
    patch.write_bytes(f"--- a/{src}\n+++ b/{src}\n@@ -1 +1 @@\n-old\n+new\n".encode())
    monkeypatch.setattr(g, "PATCH", patch)
    monkeypatch.setattr(g, "compile_solver", fake_compile)
    staged = g.upgrade(base, tmp_path)
    assert (base / g.NATIVE / g.SOLVER).read_bytes() == b"original"
    binary = (staged / g.NATIVE / g.SOLVER).read_bytes()
    assert binary.splitlines() == [b"new"]
    with ZipFile(staged / "avbd-sources.zip") as archive:
        assert archive.read("avbd/" + src) == binary
        assert archive.read("avbd/" + src.replace("example.cuh", g.PAGE.name)) == g.PAGE.read_bytes()
    assert g.upgrade(staged, tmp_path) == staged


def fake_compile(work, source):
    code = source / "tools/experiments/avbd_envelope/example.cuh"
    (work / "af_instant_solver_resident.exe").write_bytes(code.read_bytes())
    return work


def test_damaged_source_archive_is_rejected_before_compilation(guide, tmp_path):
    g, base = guide
    (base / "avbd-sources.zip").write_bytes(b"damaged")
    with pytest.raises(ValueError, match="Qualified AVBD bundle changed"):
        g.upgrade(base, tmp_path)
