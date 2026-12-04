"""Promote exactly the verified files while retaining the preceding delivery."""

import json
import shutil
from contextlib import ExitStack
from pathlib import Path
from tempfile import mkdtemp

from release_evidence import archive_name, fingerprint, version_number

RECEIPTS = (
    "attachment-build-manifest.json",
    "weighted-build-manifest.json",
    "portable-build.json",
    "qualification.json",
)


class RecoveryRequired(RuntimeError):
    """A previous delivery could not be fully restored."""


def destinations(dist, version):
    folder = dist / version_number(version)
    archive = archive_name(version)
    names = ("AnthroForge.dist", archive, *RECEIPTS)
    result = {n: (dist if n == archive else folder) / n for n in names}
    for path in result.values():
        if path.resolve() != path.absolute():
            raise ValueError(f"Release destination is redirected: {path}")
    return result


def prepare(rc, next_dir, receipt):
    version = receipt["version"]
    name = archive_name(version)
    next_dir.mkdir()
    shutil.copytree(rc / "payload/AnthroForge.dist", next_dir / "AnthroForge.dist")
    shutil.copy2(rc / "payload" / name, next_dir / name)
    if fingerprint(next_dir, version) != receipt["files"]:
        raise ValueError("Staged application or source archive changed after qualification.")
    (next_dir / "qualification.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")


def swap(next_dir, previous, targets, undo):
    # Withdraw the old receipt first. Publish the new receipt after the payload.
    for name in ("qualification.json", *(n for n in targets if n != "qualification.json")):
        target = targets[name]
        if target.exists():
            target.rename(previous / name)
            undo.callback((previous / name).rename, target)
    for name, target in targets.items():
        staged = next_dir / name
        if staged.exists():
            staged.rename(target)
            undo.callback(target.rename, staged)


def verify_install(dist, targets, receipt):
    version = receipt["version"]
    if fingerprint(dist / version, version, dist) != receipt["files"]:
        raise ValueError("Installed files differ from the qualified payload.")
    if json.loads(targets["qualification.json"].read_bytes()) != receipt:
        raise ValueError("Installed receipt differs from the qualification record.")


def publish(work, targets, verify):
    previous, undo = work / "previous", ExitStack()
    previous.mkdir()
    try:
        swap(work / "next", previous, targets, undo)
        verify(targets)
    except BaseException:
        try:
            undo.close()
        except BaseException as error:
            raise RecoveryRequired(f"Restore the previous delivery from {work}") from error
        raise
    undo.pop_all()


def under_lock(dist, work, version, recheck, verify):
    lock = dist / ".rc-promotion.lock"
    targets = destinations(dist, version)
    targets["qualification.json"].parent.mkdir(parents=True, exist_ok=True)
    with lock.open("x", encoding="utf-8") as stream:
        stream.write(str(work))
    try:
        recheck()
        publish(work, targets, verify)
    except RecoveryRequired:
        raise
    except BaseException:
        lock.unlink()
        raise
    lock.unlink()


def install(rc, dist, receipt, recheck):
    history = dist / ".rc-history"
    if history.resolve() != history.absolute():
        raise ValueError(f"Release history is redirected: {history}")
    history.mkdir(parents=True, exist_ok=True)
    work = Path(mkdtemp(prefix=version_number(receipt["version"]) + "-", dir=history))
    try:
        prepare(rc, work / "next", receipt)
        under_lock(
            dist, work, receipt["version"], recheck, lambda t: verify_install(dist, t, receipt)
        )
    finally:
        if not (work / "previous").exists():
            shutil.rmtree(work)
