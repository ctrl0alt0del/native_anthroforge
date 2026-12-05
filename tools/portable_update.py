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
from release_tags import main_versions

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


def installed_runtime(dist, version):
    return dist / version / "AnthroForge.dist/anthroforge/_runtime"


def installed_avbd(root, dist, revision):
    current = installed_runtime(dist, revision["version"]) / "avbd"
    if current.is_dir():
        return current
    for version in main_versions(root, revision["main"]):
        bundle = installed_runtime(dist, version) / "avbd"
        if bundle.is_dir():
            return bundle
    raise ValueError("No installed AVBD bundle found on the release history of main. "
                     "Set AF_AVBD_BUNDLE or AF_AVBD_SOURCE to supply the qualified solver.")


def installed_inputs(root, env, dist, revision, mode):
    runtime = installed_runtime(dist, revision["version"])
    if not (env.get("AF_AVBD_BUNDLE") or env.get("AF_AVBD_SOURCE")):
        bundle = installed_avbd(root, dist, revision)
        env["AF_AVBD_BUNDLE"] = str(bundle)
        if mode == "quick" and bundle == runtime / "avbd":
            env["AF_PORTABLE_INSTALLED_AVBD"] = str(bundle)
        print(f"Using installed AVBD bundle: {bundle}", flush=True)
    if (runtime / "quadwild").is_dir():
        env["AF_QUADWILD_INPUT"] = str(runtime / "quadwild")
    if env.get("AF_AVBD_BUNDLE") and not env.get("AF_AVBD_SOURCE"):
        env["AF_AVBD_SOURCE"] = worker_source(root, Path(env["AF_AVBD_BUNDLE"]))


def sdk_environment(root, primary):
    env = {}
    for key, name in (
        ("AF_QT_SDK", "qt/6.12.0/msvc2022_64"),
        ("AF_CUDA_ROOT", "cuda-12.8.1/toolkit"),
    ):
        env[key] = os.getenv(key) or str(sdk(root, primary, name))
    return env


def inputs(root, source, attempt, revision, mode):
    primary = primary_dist(root).parent
    env = build_environment(root, source) | sdk_environment(root, primary)
    env.update(
        AF_RC_DIR=str(attempt),
        AF_RC_REVISION=revision["commit"],
        AF_BUILD_VERSION=revision["version"],
    )
    if mode != "native":
        installed_inputs(root, env, primary / "dist", revision, mode)
    return env


def build_command(source, mode):
    script = ROOT / "tools/qualify-release.ps1"
    shell = shutil.which("pwsh.exe") or "powershell.exe"
    cmd = [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)]
    cmd.extend(["-SourceRoot", str(source)])
    return cmd + {"quick": ["-Quick"], "native": ["-NativeOnly"], "full": []}[mode]


def compile_selected(root, source, attempt, revision, mode):
    checkout(root, source, revision["commit"])
    env = inputs(root, source, attempt, revision, mode)
    subprocess.run(build_command(source, mode), cwd=source, env=env, check=True)
    if git(source, "rev-parse", "HEAD") != revision["commit"] or git(
        source, "diff", "--name-only", "HEAD"
    ):
        raise ValueError("The selected source changed during the build.")


def current(root, revision):
    branch_builds.refresh(root)
    latest = branch_builds.revision(root, revision["branch"])
    if latest != revision:
        raise ValueError(
            "The branch, main or release tag changed during qualification. The RC was retained."
        )


def deliver_quick(attempt, dist, revision):
    stage, version = attempt / "next", revision["version"]
    for path in (stage / "AnthroForge.dist/AnthroForge.exe", stage / archive_name(version)):
        if not path.is_file():
            raise FileNotFoundError(path)
    (stage / "portable-build.json").write_text(json.dumps(dict(mode="quick", **revision)), "utf-8")
    under_lock(dist, attempt, version, lambda: None, lambda _: None)
    shutil.rmtree(attempt)


def matches_receipt(path, identity, revision):
    if not path.is_file() or not identity.is_file():
        return False
    try:
        receipt, pinned = json.loads(path.read_bytes()), json.loads(identity.read_bytes())
    except ValueError:
        return False
    return (
        receipt.get("commit") == revision["commit"] == pinned.get("revision")
        and receipt.get("version") == revision["version"]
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
    return any(matches_receipt(path, identity, revision) for path in receipts)


def deliver_full(root, attempt, dist, revision):
    receipt = qualification_receipt(attempt, revision)
    (attempt / "qualification.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    install(attempt, dist, receipt, lambda: current(root, revision))


def deliver_native(attempt, dist):
    generated = attempt / "dev/bin"
    for name in ("af_native.dll", "af_viewport.dll", "af_profiler.dll", "libomp.dll"):
        if not (generated / name).is_file():
            raise FileNotFoundError(generated / name)
    target = dist.parent / "build/dev/bin"
    target.parent.mkdir(parents=True, exist_ok=True)
    swap_native(generated, target, attempt / "previous-bin")


def swap_native(generated, target, previous):
    if target.resolve() != target.absolute():
        raise ValueError(f"Dev binary directory is redirected: {target}")
    if target.exists():
        target.rename(previous)
    try:
        generated.rename(target)
    except OSError:
        if previous.exists():
            previous.rename(target)
        raise


def publish(root, mode, revision, attempt):
    dist = primary_dist(root)
    if mode == "native":
        deliver_native(attempt, dist)
        print(f"Rebuilt {dist.parent / 'build/dev/bin'}", flush=True)
        shutil.rmtree(attempt / "dev")
        if (attempt / "previous-bin").exists():
            print(f"Previous binaries retained at {attempt / 'previous-bin'}", flush=True)
        return
    if mode == "quick":
        deliver_quick(attempt, dist, revision)
    else:
        deliver_full(root, attempt, dist, revision)
    print(f"Installed {dist / revision['version'] / 'AnthroForge.dist'}", flush=True)


def perform(root, mode, revision, workspace):
    attempt = Path(mkdtemp(prefix=mode + "-", dir=workspace))
    print(f"Building {revision['branch']} at {revision['commit']}.", flush=True)
    print(f"Build directory: {attempt}", flush=True)
    key = hashlib.sha256(revision["branch"].encode()).hexdigest()[:12]
    source = attempt / "src" if mode == "full" else workspace / key
    print("AF_PROGRESS checkout", flush=True)
    compile_selected(root, source, attempt, revision, mode)
    print("AF_PROGRESS install", flush=True)
    publish(root, mode, revision, attempt)


def acquire_lock(workspace):
    lock = QLockFile(str(workspace / "build.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        raise ValueError("A portable build is already running.")
    return lock


def run_selected(root, mode, revision):
    if revision != branch_builds.revision(root, revision["branch"]):
        raise ValueError("The requested build source changed. Refresh and retry.")
    workspace = primary_dist(root).parent / "build/portable-manager"
    workspace.mkdir(parents=True, exist_ok=True)
    lock = acquire_lock(workspace)
    try:
        if mode == "quick" and already_installed(primary_dist(root), revision):
            print(f"Already installed at {revision['commit']}.")
            return
        perform(root, mode, revision, workspace)
    finally:
        lock.unlock()


def current_quick():
    branch_builds.refresh(ROOT)
    run_selected(ROOT, "quick", branch_builds.revision(ROOT))


if __name__ == "__main__":
    current_quick()
