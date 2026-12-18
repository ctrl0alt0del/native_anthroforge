"""Exercise the release gate with local Git remotes and small portable payloads."""

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

TOOLS = Path(__file__).resolve().parents[1] / "tools"


def test_portable_build_includes_rigidrbf_contact_predicates(monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS))
    import package_release
    from igl.predicates import find_intersections

    options = package_release.nuitka_options().split()
    assert f"--include-module={find_intersections.__module__}" in options


def test_staging_rejects_an_unidentified_candidate(monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS))
    import package_release

    monkeypatch.setenv("AF_RC_REVISION", "a" * 40)
    monkeypatch.setattr(package_release, "build_identity", lambda: {"revision": "unavailable"})
    with pytest.raises(ValueError, match="Staged build identity"):
        package_release.package_identity()


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True).strip()


def authored(root, *args):
    return git(root, "-c", "user.name=RC", "-c", "user.email=rc@example.invalid", *args)


def commit(root, file, content):
    (root / file).write_text(content)
    git(root, "add", file)
    authored(root, "commit", "-m", file)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS))
    import release_candidate

    origin, work = tmp_path / "origin", tmp_path / "work"
    git(tmp_path, "init", "-b", "main", str(origin))
    commit(origin, ".gitignore", "dist/\n")
    commit(origin, "pyproject.toml", '[project]\nversion = "0.1.0"\n')
    git(origin, "tag", "0.4.6")
    git(tmp_path, "clone", str(origin), str(work))
    return release_candidate, origin, work


def junit(path, names):
    suite = ElementTree.Element("testsuite")
    for name in names:
        module, test = name.rsplit(".", 1)
        ElementTree.SubElement(suite, "testcase", classname=module, name=test)
    ElementTree.ElementTree(suite).write(path)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def fake_binaries(rc, identity):
    from release_evidence import built_binaries

    runtime = rc / "payload/AnthroForge.dist/anthroforge/_runtime"
    write_json(runtime / "build.json", identity)
    (runtime / "bin").mkdir()
    for binary in built_binaries(rc):
        binary.parent.mkdir(parents=True, exist_ok=True)
        binary.write_bytes(binary.name.encode())
        shutil.copy2(binary, runtime / "bin" / binary.name)


def fake_reports(rc, version, moved):
    from release_evidence import CANARIES

    junit(rc / "native.xml", ["native.mesh"])
    junit(rc / "pytest.xml", CANARIES)
    native = dict(path=str(moved / "anthroforge/_runtime/bin/af_native.dll"))
    report = dict(doctor=dict(application=version, native=native), passed=True)
    report.update(executable=str(moved / "AnthroForge.exe"), native_window_verified=True)
    write_json(rc / "portable/portable-check.json", report)


def fake_build(root, rc, revision):
    from release_evidence import archive_name, record_test_inputs

    app, moved = rc / "payload/AnthroForge.dist", rc / "Relocated App"
    fake_binaries(rc, dict(revision=revision["commit"], tracked_changes=False, packaged=True))
    (app / "AnthroForge.exe").write_bytes(b"fixture")
    shutil.copytree(app, moved)
    with ZipFile(app.parent / archive_name(revision["version"]), "w") as archive:
        archive.write(root / "pyproject.toml", "anthroforge/pyproject.toml")
    record_test_inputs(rc, revision["version"])
    fake_reports(rc, revision["version"], moved)


@pytest.fixture
def qualified(repo, tmp_path, monkeypatch):
    gate, _, work = repo
    monkeypatch.setattr(gate, "build", fake_build)
    rc = tmp_path / "candidate"
    gate.qualify(work, rc)
    return gate, work, rc


def test_stale_clean_branch_names_missing_fix_before_build(repo, tmp_path):
    gate, origin, work = repo
    commit(origin, "mmp-fix", "fixed")
    with pytest.raises(ValueError, match="mmp-fix"):
        gate.qualify(work, tmp_path / "candidate")
    assert not (tmp_path / "candidate").exists()


@pytest.mark.parametrize("name", ["pyproject.toml", "new_source.py"])
def test_uncommitted_inputs_are_rejected(repo, name):
    gate, _, work = repo
    (work / name).write_text("dirty")
    with pytest.raises(ValueError, match="pending"):
        gate.preflight(work)


def test_remote_unavailable_is_blocking(repo):
    gate, _, work = repo
    git(work, "remote", "set-url", "origin", str(work / "missing"))
    with pytest.raises(subprocess.CalledProcessError):
        gate.preflight(work)


def test_an_integrated_branch_can_release_and_preserve_customer_files(qualified):
    gate, work, rc = qualified
    version = work / "dist/0.4.6"
    version.mkdir(parents=True)
    project = version / "my skeleton.anthroforge"
    project.write_bytes(b"customer")
    gate.promote(work, rc)
    assert (version / "AnthroForge.dist/AnthroForge.exe").read_bytes() == b"fixture"
    assert (version / "qualification.json").read_bytes() == (rc / "qualification.json").read_bytes()
    assert (work / "dist/AnthroForge-0.4.6-source.zip").is_file()
    assert project.read_bytes() == b"customer"


def test_ahead_only_commit_must_be_integrated_before_release(repo):
    gate, _, work = repo
    commit(work, "candidate", "feature")
    with pytest.raises(ValueError, match="Integrate candidate"):
        gate.preflight(work)


def test_origin_moves_after_copy_and_before_install(repo, qualified, monkeypatch):
    import release_install

    gate, work, rc = qualified
    prepare = release_install.prepare

    def advance(*args):
        prepare(*args)
        commit(repo[1], "late-fix", "fixed")

    monkeypatch.setattr(release_install, "prepare", advance)
    with pytest.raises(ValueError, match="late-fix"):
        gate.promote(work, rc)
    assert not (work / "dist/0.4.6/qualification.json").exists()


def test_concurrent_or_interrupted_promotion_blocks_the_next_writer(qualified):
    gate, work, rc = qualified
    dist = work / "dist"
    dist.mkdir()
    lock = dist / ".rc-promotion.lock"
    lock.write_text("first publisher")
    with pytest.raises(FileExistsError):
        gate.promote(work, rc)
    assert lock.read_text() == "first publisher"
    assert not (dist / "0.4.6/qualification.json").exists()


def test_new_main_invalidates_prior_qualification(repo, qualified):
    gate, work, rc = qualified
    commit(repo[1], "new-fix", "fixed")
    with pytest.raises(ValueError, match="new-fix"):
        gate.promote(work, rc)
    assert not (work / "dist").exists()


@pytest.mark.parametrize("file", ["AnthroForge.dist/AnthroForge.exe", "unexpected.dll", "zip"])
def test_modified_or_added_release_files_cannot_ship(qualified, file):
    gate, work, rc = qualified
    payload = rc / "payload"
    if file == "zip":
        with ZipFile(next(payload.glob("*.zip")), "a") as archive:
            archive.writestr("another", "addition")
    else:
        path = payload / (file if "/" in file else "AnthroForge.dist/" + file)
        path.write_bytes(b"replacement")
    with pytest.raises(ValueError, match="after qualification"):
        gate.promote(work, rc)
    assert not (work / "dist/0.4.6/qualification.json").exists()


def test_substituting_old_native_build_is_blocked(qualified):
    gate, work, rc = qualified
    (rc / "payload/AnthroForge.dist/anthroforge/_runtime/bin/af_native.dll").write_bytes(b"old")
    with pytest.raises(ValueError, match="fresh build: af_native.dll"):
        gate.promote(work, rc)


def test_changed_standalone_cuda_binary_is_blocked(repo, tmp_path, monkeypatch):
    from release_evidence import native_evidence

    name = "af_attachment_cuda.dll"
    monkeypatch.setitem(sys.modules, "attachment_bundle", SimpleNamespace(FILES=(name,)))
    (tmp_path / "src/native/attachment_math").mkdir(parents=True)
    identity = dict(revision="candidate", tracked_changes=False, packaged=True)
    fake_binaries(tmp_path, identity)
    runtime = tmp_path / "payload/AnthroForge.dist/anthroforge/_runtime"
    (runtime / "bin" / name).write_bytes(b"stale")
    with pytest.raises(ValueError, match=name):
        native_evidence(tmp_path, runtime, "candidate")


@pytest.mark.parametrize("mode", ["absent", "skipped", "failure"])
def test_critical_regressions_must_actually_pass(qualified, mode):
    gate, work, rc = qualified
    path = rc / "pytest.xml"
    report = ElementTree.parse(path)
    case = report.find(".//testcase[@classname='test_guided_paths']")
    assert case is not None
    if mode == "absent":
        report.getroot().remove(case)
    else:
        ElementTree.SubElement(case, mode)
    report.write(path)
    with pytest.raises(ValueError, match="regression checks|failing suite"):
        gate.promote(work, rc)


def test_failed_post_install_verification_restores_all_previous_files(qualified, monkeypatch):
    import release_install

    gate, work, rc = qualified
    gate.promote(work, rc)
    old = work / "dist/0.4.6/AnthroForge.dist/AnthroForge.exe"
    old.write_bytes(b"previous")
    receipt = work / "dist/0.4.6/qualification.json"
    receipt.write_text("previous receipt")
    monkeypatch.setattr(release_install, "verify_install", fail_verification)
    with pytest.raises(ValueError, match="test fault"):
        gate.promote(work, rc)
    assert old.read_bytes() == b"previous" and receipt.read_text() == "previous receipt"
    assert not (work / "dist/.rc-promotion.lock").exists()


def fail_verification(*_args):
    raise ValueError("test fault")


def test_development_tools_cannot_overwrite_an_installation(repo):
    from release_paths import staging_path

    _, _, work = repo
    with pytest.raises(ValueError, match="promote"):
        staging_path(work / "dist/0.4.6/AnthroForge.dist")
    assert staging_path(work / "build/portable") == work / "build/portable"


def test_branch_window_distinguishes_local_remote_and_retained_commits(repo):
    import branch_builds

    _, origin, work = repo
    git(origin, "switch", "-c", "feature")
    commit(origin, "remote-change", "upstream work")
    git(work, "switch", "-c", "feature")
    commit(work, "local-change", "local work")
    rows = branch_builds.inventory(work)["branches"]
    assert rows[0]["ref"] == branch_builds.MAIN and rows[0]["ahead"] == 0
    tips = {r["scope"]: r for r in rows if r["name"] == "feature"}
    assert tips["local"]["commits"][0][2] == "local-change"
    assert tips["origin"]["commits"][0][2] == "remote-change"


def test_stale_gui_selection_requires_refresh(repo):
    import branch_builds

    _, origin, work = repo
    sha = git(work, "rev-parse", "HEAD")
    commit(origin, "new-feature", "new tip")
    with pytest.raises(ValueError, match="moved"):
        branch_builds.cli(work, ["quick", branch_builds.MAIN, sha, sha, "0.4.6"])


def test_current_view_lists_only_main_commits_missing_locally(repo):
    import branch_builds

    _, origin, work = repo
    git(work, "switch", "-c", "experiment")
    commit(work, "local-only", "unpublished")
    commit(origin, "main-only", "published")
    info = branch_builds.inventory(work)
    assert [c[2] for c in info["current"]["missing"]] == ["main-only"]
    row = next(b for b in info["branches"] if b["name"] == "experiment")
    assert [c[2] for c in row["commits"]] == ["local-only"]
    with pytest.raises(ValueError, match="currently checked out"):
        branch_builds.revision(work, "refs/heads/main")
    git(work, "switch", "--detach")
    assert branch_builds.inventory(work)["current"] is None


def test_version_follows_published_first_parent_release_tags(repo):
    import branch_builds

    _, origin, work = repo
    git(origin, "switch", "-c", "side")
    commit(origin, "feature", "branch")
    git(origin, "tag", "9.0.0")
    git(origin, "switch", "main")
    authored(origin, "merge", "--no-ff", "side", "-m", "merge")
    git(work, "tag", "8.0.0")
    assert branch_builds.inventory(work)["version"] == "0.4.6"
    authored(origin, "tag", "-a", "v0.4.7", "-m", "release")
    assert branch_builds.inventory(work)["version"] == "0.4.7"


def test_missing_remote_tag_keeps_commits_visible_and_blocks_build(repo):
    import branch_builds

    _, origin, work = repo
    git(origin, "tag", "-d", "0.4.6")
    info = branch_builds.inventory(work)
    assert info["version"] is None and info["branches"]
    with pytest.raises(ValueError, match="release tag"):
        branch_builds.revision(work)


def test_staged_versions_follow_tag_without_editing_committed_source(repo, tmp_path):
    from stamp_portable import stamp

    package = tmp_path / "anthroforge"
    package.mkdir()
    module = package / "__init__.py"
    module.write_text('__version__ = "0.1.0"\n')
    spec = tmp_path / "pysidedeploy.spec"
    spec.write_text("extra_args = --product-version=0.1.0 --file-version=0.1.0\n")
    stamp(tmp_path, "0.4.7")
    assert "0.4.7" in module.read_text()
    assert spec.read_text().count("0.4.7") == 2


def test_native_install_restores_previous_bin_if_replacement_fails(repo, tmp_path):
    from portable_update import swap_native

    target, backup = tmp_path / "bin", tmp_path / "previous"
    target.mkdir()
    (target / "custom.pdb").touch()
    with pytest.raises(OSError):
        swap_native(tmp_path / "missing", target, backup)
    assert (target / "custom.pdb").is_file() and not backup.exists()


def small_compile(root, source, attempt, revision, mode):
    import portable_update
    from release_evidence import archive_name

    portable_update.checkout(root, source, revision["commit"])
    if mode == "full":
        fake_build(root, attempt, revision)
        return
    app = attempt / "next/AnthroForge.dist"
    app.mkdir(parents=True)
    (app / "AnthroForge.exe").write_text((source / "feature").read_text())
    (app.parent / archive_name(revision["version"])).write_bytes(b"fixture archive")


def test_quick_reuses_checkout_and_installs_the_selected_branch(repo, monkeypatch):
    import branch_builds
    import portable_update

    _, _, work = repo
    git(work, "switch", "-c", "experiment")
    branch_builds.refresh(work)
    monkeypatch.setattr(portable_update, "compile_selected", small_compile)
    for value in ("first", "next"):
        commit(work, "feature", value)
        revision = branch_builds.revision(work, "refs/heads/experiment")
        portable_update.run_selected(work, "quick", revision)
        assert (work / "dist/0.4.6/AnthroForge.dist/AnthroForge.exe").read_text() == value
    assert len(list((work / "build/portable-manager").glob("*/.git"))) == 1
    assert not (work / "dist/0.4.6/qualification.json").exists()


def test_full_qualifies_main_without_switching_the_worktree(repo, monkeypatch):
    import branch_builds
    import portable_update

    _, _, work = repo
    git(work, "switch", "-c", "experiment")
    commit(work, "feature", "ship this")
    branch_builds.refresh(work)
    revision = branch_builds.revision(work)
    monkeypatch.setattr(portable_update, "compile_selected", small_compile)
    portable_update.run_selected(work, "full", revision)
    receipt = json.loads((work / "dist/0.4.6/qualification.json").read_bytes())
    assert receipt["commit"] == git(work, "rev-parse", "main")
    assert receipt["checks"]["packaged_desktop"]
    assert git(work, "branch", "--show-current") == "experiment"


def test_quick_skips_an_already_installed_commit_with_its_source_archive(repo, tmp_path):
    import portable_update

    revision = dict(version="0.4.6", commit="fixture")
    folder = tmp_path / "dist/0.4.6"
    app = folder / "AnthroForge.dist"
    write_json(
        app / "anthroforge/_runtime/build.json", dict(revision="fixture", tracked_changes=False)
    )
    write_json(folder / "portable-build.json", revision)
    (app / "AnthroForge.exe").touch()
    assert not portable_update.already_installed(folder.parent, revision)
    (folder.parent / "AnthroForge-0.4.6-source.zip").touch()
    assert portable_update.already_installed(folder.parent, revision)


@pytest.fixture
def new_release(repo):
    import branch_builds

    _, origin, work = repo
    commit(origin, "feature", "new release")
    git(origin, "tag", "v0.4.7")
    branch_builds.refresh(work)
    return work, work / "dist", branch_builds.revision(work)


def install_solver(dist, version):
    from portable_update import installed_runtime

    bundle = installed_runtime(dist, version) / "avbd"
    worker = "tools/runtime/skin/application_worker.py"
    data = b"fixture solver"
    record = dict(size=len(data), sha256=hashlib.sha256(data).hexdigest())
    write_json(bundle / "manifest.json", dict(schema=1, revision="fixture", files={worker: record}))
    (bundle / worker).parent.mkdir(parents=True)
    (bundle / worker).write_bytes(data)
    return bundle


@pytest.mark.parametrize("mode", ["quick", "full"])
def test_new_release_verifies_previous_published_solver(new_release, mode, monkeypatch, tmp_path):
    from avbd_reuse import configured
    from portable_update import installed_inputs

    work, dist, revision = new_release
    previous = install_solver(dist, "0.4.6")
    install_solver(dist, "0.4.8")
    env = {}
    installed_inputs(work, env, dist, revision, mode)
    assert env["AF_AVBD_BUNDLE"] == str(previous) and "AF_PORTABLE_INSTALLED_AVBD" not in env
    monkeypatch.setenv("AF_AVBD_BUNDLE", env["AF_AVBD_BUNDLE"])
    assert configured(tmp_path / "reused")
    (previous / "tools/runtime/skin/application_worker.py").write_bytes(b"changed")
    with pytest.raises(ValueError, match="Qualified AVBD bundle changed"):
        configured(tmp_path / "rejected")


def test_quick_prefers_current_install_and_respects_explicit_solver(new_release):
    from portable_update import installed_inputs

    work, dist, revision = new_release
    previous = install_solver(dist, "0.4.6")
    current = install_solver(dist, "0.4.7")
    env = {}
    installed_inputs(work, env, dist, revision, "quick")
    assert env["AF_PORTABLE_INSTALLED_AVBD"] == env["AF_AVBD_BUNDLE"] == str(current)
    for override in ({"AF_AVBD_SOURCE": "solver"}, {"AF_AVBD_BUNDLE": str(previous)}):
        env = override.copy()
        installed_inputs(work, env, dist, revision, "quick")
        assert env.items() >= override.items() and "AF_PORTABLE_INSTALLED_AVBD" not in env
        assert ("AF_AVBD_BUNDLE" in env) == ("AF_AVBD_BUNDLE" in override)


def test_missing_installed_solver_names_supported_inputs(new_release):
    from portable_update import installed_inputs

    work, dist, revision = new_release
    with pytest.raises(ValueError, match="AF_AVBD_BUNDLE or AF_AVBD_SOURCE"):
        installed_inputs(work, {}, dist, revision, "quick")
