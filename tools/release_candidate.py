"""Qualify and promote a Windows release from one committed revision."""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

from release_evidence import evidence, fingerprint, version_number
from release_install import install
from release_paths import staging_path

ROOT = Path(__file__).resolve().parents[1]


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root, text=True, encoding="utf-8").strip()


def upstream(root):
    line = git(root, "ls-remote", "--exit-code", "origin", "refs/heads/main")
    commit, ref = line.split()
    if ref != "refs/heads/main":
        raise ValueError(f"Unexpected upstream ref {ref}")
    exists = subprocess.run(["git", "cat-file", "-e", f"{commit}^{{commit}}"], cwd=root)
    if exists.returncode:
        git(root, "fetch", "--no-tags", "origin", commit)
    return commit


def preflight(root):
    head, main = git(root, "rev-parse", "HEAD"), upstream(root)
    errors = []
    if git(root, "status", "--porcelain", "--untracked-files=all"):
        errors.append("Commit or set aside pending tracked and untracked changes.")
    relation = subprocess.run(["git", "merge-base", "--is-ancestor", main, head], cwd=root)
    if relation.returncode:
        missing = git(root, "log", "-6", "--oneline", f"{head}..{main}")
        errors.append(f"Candidate {head} must contain origin/main {main}. Missing:\n{missing}")
    elif head != main:
        errors.append(f"Integrate candidate {head} into origin/main {main} before cutting an RC.")
    if errors:
        raise ValueError("\n".join(errors))
    version = tomllib.loads((root / "pyproject.toml").read_text("utf-8"))["project"]["version"]
    return dict(commit=head, main=main, version=version_number(version))


def build_environment(root, source):
    keep = ("AF_AVBD_BUNDLE", "AF_AVBD_SOURCE", "AF_QT_SDK", "AF_CUDA_ROOT")
    remove = ("AF_", "ANTHROFORGE_", "PYTHON", "UV_", "PYTEST_", "QT_", "QML", "VIRTUAL_ENV")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(remove)}
    env.update({key: str(Path(os.environ[key]).resolve()) for key in keep if os.getenv(key)})
    env.setdefault("AF_QT_SDK", str(root / ".tools/qt/6.12.0/msvc2022_64"))
    env.setdefault("AF_CUDA_ROOT", str(root / ".tools/cuda-12.8.1/toolkit"))
    env.update(PYTHONPATH=str(source / "src"), PYTHONDONTWRITEBYTECODE="1")
    env["AF_RC_DIR"] = str(source.parent)
    return env


def build(root, rc, revision):
    source = rc / "src"
    git(root, "clone", "--local", "--no-checkout", str(root), str(source))
    git(source, "checkout", "--detach", revision["commit"])
    script = source / "tools/qualify-release.ps1"
    shell = shutil.which("pwsh.exe") or "powershell.exe"
    cmd = [shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script)]
    env = build_environment(root, source) | {"AF_RC_REVISION": revision["commit"]}
    subprocess.run(cmd, cwd=source, env=env, check=True)
    changed = git(source, "diff", "--name-only", "HEAD")
    if git(source, "rev-parse", "HEAD") != revision["commit"] or changed:
        raise ValueError("Build or tests changed the candidate source.")


def fresh_directory(root, rc):
    rc = staging_path(rc)
    if rc.is_relative_to(root) and not rc.is_relative_to(root / "build"):
        raise ValueError("Use a fresh RC directory outside the checkout or under build/.")
    rc.mkdir(parents=True, exist_ok=False)


def qualify(root, rc):
    revision = preflight(root)
    fresh_directory(root, rc)
    build(root, rc, revision)
    receipt = qualification_receipt(rc, revision)
    if preflight(root) != revision:
        raise ValueError("Candidate or origin/main moved during qualification. Start a new RC.")
    (rc / "qualification.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    return revision


def qualification_receipt(rc, revision):
    checks = evidence(rc, revision)
    files = fingerprint(rc / "payload", revision["version"])
    if files != json.loads((rc / "test-inputs.json").read_bytes()):
        raise ValueError("Payload changed during acceptance. Start a new RC.")
    return dict(schema=1, **revision, checks=checks, files=files)


def primary_dist(root):
    common = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    if common.name != ".git" or not common.is_dir():
        raise ValueError("Cannot identify the primary project checkout.")
    return common.parent / "dist"


def ensure_current(root, receipt):
    current = preflight(root)
    if receipt.get("schema") != 1 or any(receipt.get(k) != v for k, v in current.items()):
        raise ValueError("Qualification does not match the current candidate and origin/main.")
    return current


def promote(root, rc):
    receipt = json.loads((rc / "qualification.json").read_text("utf-8"))
    current = ensure_current(root, receipt)
    if json.loads((rc / "test-inputs.json").read_bytes()) != receipt["files"]:
        raise ValueError("Receipt differs from the inputs exercised by acceptance.")
    if evidence(rc, current) != receipt["checks"]:
        raise ValueError("Qualification evidence changed. Start a new RC.")
    install(rc, primary_dist(root), receipt, lambda: ensure_current(root, receipt))
    return current


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check")
    for name in ("qualify", "promote"):
        commands.add_parser(name).add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.command == "check":
        return preflight(ROOT)
    action = qualify if args.command == "qualify" else promote
    return action(ROOT, args.directory.resolve())


if __name__ == "__main__":
    try:
        print(json.dumps(main(), indent=2))
    except (ValueError, OSError, KeyError, RuntimeError, subprocess.CalledProcessError) as error:
        sys.exit(f"Release blocked: {error}")
