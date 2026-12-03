"""Save policy and project adoption are shared across UI and automation."""

from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import context_saves
from .history import History
from .storage import FileLock, atomic_save, read_package

if TYPE_CHECKING:
    from .session import Session


def save(session: "Session", path: str, blocked_policy: str) -> dict[str, Any]:
    context_saves.require_committed(session)
    if blocked_policy not in ("wait", "checkpoint", "pending"):
        raise ValueError("Explicit blocked_policy must be wait, checkpoint, or pending.")
    session.scheduler.tick()
    if context_saves.pending(session) and blocked_policy == "pending":
        return {"status": "pending", "jobs": context_saves.pending(session)}
    if blocked_policy == "wait":
        session.scheduler.wait(writes_only=True)
    document = context_saves.project(session, checkpoints=blocked_policy == "checkpoint")
    return save_snapshot(session, Path(path).resolve(), document)


def save_snapshot(session: "Session", target: Path, document: Any) -> dict[str, Any]:
    lock = lock_target(session, target)
    try:
        atomic_save(target, document, session.resources.snapshot())
    except Exception:
        if lock is not session.file_lock:
            lock.close()
        raise
    return finish_save(session, target, lock, document.revision)


def lock_target(session: "Session", target: Path) -> FileLock:
    if session.file_lock and session.file_lock.path == target:
        return session.file_lock  # type: ignore[no-any-return]
    return FileLock(target)


def finish_save(session: "Session", target: Path, lock: FileLock, revision: int) -> dict[str, Any]:
    if session.file_lock and session.file_lock is not lock:
        session.file_lock.close()
    session.path, session.file_lock = target, lock
    session.saved_revision = revision
    return {"status": "saved", "path": str(target), "revision": revision}


def finish_recovery(session: "Session", lock: FileLock) -> None:
    if session.file_lock is not None and session.file_lock is not lock:
        session.file_lock.close()
    lock.close()
    session.path, session.file_lock = None, None
    session.saved_revision = -1


def open_project(session: "Session", path: str) -> dict[str, Any]:
    target = Path(path).resolve(strict=True)
    lock = lock_target(session, target)
    try:
        document, assets = read_package(target, session.engine)
    except Exception:
        if lock is not session.file_lock:
            lock.close()
        raise
    adopt(session, document, assets)
    finish_save(session, target, lock, document.revision)
    synchronize_loaded(session)
    return session.describe()


def adopt(session: "Session", document: Any, assets: Any) -> None:
    session.contexts.close()
    session.scheduler.close()
    session._editing = session.contexts.states[""]
    session.document, session.resources = document, assets
    session.history = History(document)
    session.serial = document.revision
    session.initialize_scheduler()
    session.active_workspace = 0
    session.contexts = type(session.contexts)(session)


def synchronize_loaded(session: "Session") -> None:
    from .guide_landmarks import refresh_legacy_point_bases
    from .guide_layers import resume_previous_displacement
    from .shortcut_contexts import resume

    resume(session)
    resume_attachments(session)
    resume_previous_displacement(session)
    refresh_legacy_point_bases(session)


def resume_attachments(session: "Session") -> None:
    from .evaluation import request

    targets = {item.id for item in session.document.entities if item.parent}
    captures = {
        item.id
        for item in session.document.entities
        if item.parent and (not item.attachment.binding or item.status == "edited")
    }
    if targets and session.document.attachments_enabled:
        request(session, targets, captures)
