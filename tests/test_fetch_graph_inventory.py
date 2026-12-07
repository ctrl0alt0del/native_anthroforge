"""The test-inventory fetch script (specification §10) verifies every file before keeping it,
stays outside the repository and never writes a file that does not match. No test downloads."""

import hashlib
import json

import pytest

from tools import fetch_graph_inventory as inventory

DATA = b"solid bone\nendsolid bone\n"


@pytest.fixture
def manifest(tmp_path, monkeypatch):
    path = tmp_path / "graph_inventory.json"
    git = hashlib.sha1(b"blob %d\0" % len(DATA) + DATA, usedforsecurity=False).hexdigest()
    entry = dict(
        bone="test", fma="FMA1", name="test bone", size=len(DATA), git_sha1=git, sha256=None
    )
    source = dict(credit="Credit line.", repository="a/b", commit="c", folder="d")
    path.write_text(json.dumps(dict(source=source, notes={"n": "Note."}, bones=[entry])), "utf-8")
    monkeypatch.setattr(inventory, "MANIFEST", path)
    monkeypatch.setattr(inventory, "_downloaded", _no_network)
    return path


def test_seeded_files_are_verified_kept_and_credited(manifest, tmp_path):
    seed, dest = tmp_path / "seed", tmp_path / "dest"
    seed.mkdir()
    (seed / "FMA1.stl").write_bytes(DATA)
    assert inventory.main(["--dest", str(dest), "--seed", str(seed)]) == 0
    assert (dest / "FMA1.stl").read_bytes() == DATA
    assert "Credit line." in (dest / "CREDIT.txt").read_text("utf-8")
    assert inventory.main(["--dest", str(dest), "--check", "--pin"]) == 0
    pinned = json.loads(manifest.read_text("utf-8"))["bones"][0]["sha256"]
    assert pinned == hashlib.sha256(DATA).hexdigest()


def test_check_reports_missing_files_without_network(manifest, tmp_path):
    assert inventory.main(["--dest", str(tmp_path / "empty"), "--check"]) == 1
    assert not (tmp_path / "empty").exists()


def test_a_file_that_does_not_match_is_never_written(manifest, tmp_path, monkeypatch):
    seed, dest = tmp_path / "seed", tmp_path / "dest"
    seed.mkdir()
    (seed / "FMA1.stl").write_bytes(DATA + b" ")
    monkeypatch.setattr(inventory, "_downloaded", lambda entry, source: DATA[:-1])
    with pytest.raises(SystemExit, match="checksums"):
        inventory.main(["--dest", str(dest), "--seed", str(seed)])
    assert list(dest.iterdir()) == []


def test_the_repository_is_refused(manifest):
    with pytest.raises(SystemExit, match="outside the repository"):
        inventory.main(["--dest", str(inventory.REPOSITORY / "data"), "--check"])


def test_the_real_manifest_covers_the_specified_inventory():
    manifest = json.loads(
        (inventory.REPOSITORY / "tools" / "graph_inventory.json").read_text("utf-8")
    )
    bones = {entry["bone"] for entry in manifest["bones"]}
    assert {"femur", "hip", "sacrum", "C1", "C2", "L1", "L5", "phalanx", "carpal"} <= bones
    assert all(len(entry["git_sha1"]) == 40 and entry["size"] > 0 for entry in manifest["bones"])
    assert manifest["source"]["commit"] and "coccyx" in manifest["notes"]


def _no_network(entry, source):
    raise AssertionError("Tests never download.")
