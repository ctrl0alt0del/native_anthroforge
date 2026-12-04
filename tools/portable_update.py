"""Build a selected commit without switching the user's working tree."""

import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path
from tempfile import mkdtemp

import branch_builds
from PySide6.QtCore import QLockFile
from release_candidate import build_environment, git, primary_dist, qualification_receipt
from release_evidence import archive_name
from release_install import install, under_lock

ROOT = Path(__file__).resolve().parents[1]


def checkout(root, source, sha):
    if not source.exists():
        git(root, "clone", "--local", "--no-checkout", str(root), str(source))
    elif git(source, "status", "--porcelain"):
        raise ValueError(f"Build checkout contains edits: {source}")
    else:
        git(source, "fetch", "--no-tags", str(root), sha)
    git(source, "checkout", "--detach", sha)


def sdk(root, primary, name):
    local = root / ".tools" / name
    return local if local.is_dir() else primary / ".tools" / name


def worker_source(root, bundle):
    manifest = json.loads((bundle / "manifest.json").read_bytes())
    worker = "tools/runtime/skin/application_worker.py"
    expected = manifest["files"][worker]["sha256"]
    for block in git(root, "worktree", "list", "--porcelain").split("\n\n"):
        values = dict(line.split(" ", 1) for line in block.splitlines() if " " in line)
        folder = Path(values["worktree"])
        if values.get("HEAD") != manifest["revision"] or not (folder / worker).is_file():
            continue
        if hashlib.sha256((folder / worker).read_bytes()).hexdigest() == expected:
            return str(folder)
    return ""


def installed_inputs(root, env, runtime, mode):
    if not (env.get("AF_AVBD_BUNDLE") or env.get("AF_AVBD_SOURCE")) and (runtime / "avbd").is_dir():
        env["AF_AVBD_BUNDLE"] = str(runtime / "avbd")
        if mode == "quick":
            env["AF_PORTABLE_INSTALLED_AVBD"] = env["AF_AVBD_BUNDLE"]
    if (runtime / "quadwild").is_dir():
        env["AF_QUADWILD_INPUT"] = str(runtime / "quadwild")
    if env.get("AF_AVBD_BUNDLE") and not env.get("AF_AVBD_SOURCE"):
        env["AF_AVBD_SOURCE"] = worker_source(root, Path(env["AF_AVBD_BUNDLE"]))


def inputs(root, source, attempt, revision, mode):
    primary = primary_dist(root).parent
    env = build_environment(root, source)
    env.update(AF_RC_DIR=str(attempt), AF_RC_REVISION=revision["commit"])
    for key, name in (
        ("AF_QT_SDK", "qt/6.12.0/msvc2022_64"),
        ("AF_CUDA_ROOT", "cuda-12.8.1/toolkit"),
    ):
        env[key] = os.getenv(key) or str(sdk(root, primary, name))
    runtime = primary / "dist" / revision["version"] / "AnthroForge.dist/anthroforge/_runtime"
    installed_inputs(root, env, runtime, mode)
    return env


def compile_selected(root, source, attempt, revision, mode):
    checkout(root, source, revision["commit"])
    script = ROOT / "tools/qualify-release.ps1"
    shell = shutil.which("pwsh.exe") or "powershell.exe"
    cmd = [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)]
    cmd.extend(["-SourceRoot", str(source)])
    if mode == "quick":
        cmd.append("-Quick")
    env = inputs(root, source, attempt, revision, mode)
    subprocess.run(cmd, cwd=source, env=env, check=True)
    if git(source, "rev-parse", "HEAD") != revision["commit"] or git(
        source, "diff", "--name-only", "HEAD"
    ):
        raise ValueError("The selected source changed during the build.")


def current(root, revision):
    branch_builds.refresh(root)
    latest = branch_builds.revision(root, revision["branch"], revision["commit"])
    if latest != revision:
        raise ValueError("The branch or main moved during Full qualification. The RC was retained.")


def deliver_quick(attempt, dist, revision):
    stage, version = attempt / "next", revision["version"]
    for path in (stage / "AnthroForge.dist/AnthroForge.exe", stage / archive_name(version)):
        if not path.is_file():
            raise FileNotFoundError(path)
    (stage / "portable-build.json").write_text(json.dumps(dict(mode="quick", **revision)), "utf-8")
    under_lock(dist, attempt, version, lambda: None, lambda _: None)
    shutil.rmtree(attempt)


def matches_receipt(path, identity, commit):
    if not path.is_file() or not identity.is_file():
        return False
    try:
        receipt, pinned = json.loads(path.read_bytes()), json.loads(identity.read_bytes())
    except ValueError:
        return False
    return (
        receipt.get("commit") == commit == pinned.get("revision")
        and pinned.get("tracked_changes") is False
    )


def already_installed(dist, revision):
    folder = dist / revision["version"]
    app = folder / "AnthroForge.dist"
    archive = dist / archive_name(revision["version"])
    if not (app / "AnthroForge.exe").is_file() or not archive.is_file():
        return False
    identity = app / "anthroforge/_runtime/build.json"
    receipts = (folder / "portable-build.json", folder / "qualification.json")
    return any(matches_receipt(path, identity, revision["commit"]) for path in receipts)


def deliver_full(root, attempt, dist, revision):
    receipt = qualification_receipt(attempt, revision)
    (attempt / "qualification.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    install(attempt, dist, receipt, lambda: current(root, revision))


def perform(root, mode, revision, workspace):
    dist = primary_dist(root)
    attempt = Path(mkdtemp(prefix=mode + "-", dir=workspace))
    print(f"Building {revision['branch']} at {revision['commit']}.", flush=True)
    print(f"Build directory: {attempt}", flush=True)
    key = hashlib.sha256(revision["branch"].encode()).hexdigest()[:12]
    source = workspace / key if mode == "quick" else attempt / "src"
    compile_selected(root, source, attempt, revision, mode)
    if mode == "quick":
        deliver_quick(attempt, dist, revision)
    else:
        deliver_full(root, attempt, dist, revision)
    executable = dist / revision["version"] / "AnthroForge.dist/AnthroForge.exe"
    print(f"Installed {executable}", flush=True)


def run_selected(root, mode, revision):
    workspace = primary_dist(root).parent / "build/portable-manager"
    workspace.mkdir(parents=True, exist_ok=True)
    lock = QLockFile(str(workspace / "build.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        raise ValueError("A portable build is already running.")
    try:
        if mode == "quick" and already_installed(primary_dist(root), revision):
            print(f"Already installed at {revision['commit']}.")
            return
        perform(root, mode, revision, workspace)
    finally:
        lock.unlock()


def current_quick():
    info = branch_builds.inventory(ROOT)
    for row in info["branches"]:
        if row["ahead"]:
            print(f"{row['name']} ({row['scope']}): {row['ahead']} commits outside origin/main")
    ref = git(ROOT, "rev-parse", "--symbolic-full-name", "HEAD")
    run_selected(ROOT, "quick", branch_builds.revision(ROOT, ref, git(ROOT, "rev-parse", "HEAD")))


if __name__ == "__main__":
    current_quick()
