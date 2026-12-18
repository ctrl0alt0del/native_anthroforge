"""Qt-independent periodic recovery capture using the existing task coordinator."""

from collections.abc import Callable
from threading import Event
from time import monotonic
from typing import TYPE_CHECKING, Any

from anthroforge.core.document import Document
from anthroforge.core.jobs import Job
from anthroforge.core.scheduling import Workload

from . import context_saves
from .recovery import RecoveryStore
from .resources import Resources

if TYPE_CHECKING:
    from .session import Session

Capture = tuple[Document, Resources, str, int]


def committed(session: "Session") -> Document:
    return context_saves.project(session, checkpoints=True)


class Autosave:
    def __init__(
        self,
        store: RecoveryStore,
        notify: Callable[[dict[str, Any]], None] = lambda record: None,
        clock: Callable[[], float] = monotonic,
    ) -> None:
        self.store, self.notify, self.clock = store, notify, clock
        self.identity: Any = None
        self.interval, self.due = 0, 0.0
        self.last_revision: int | None = None
        self.job: Job | None = None
        self.last: dict[str, Any] = {}
        self.error = ""
        self.applied_limit: int | None = None

    def reset(self) -> None:
        self.identity, self.last_revision = None, None
        self.last, self.error = {}, ""

    def poll(self, session: "Session") -> None:
        self.configure(session)
        if self.job is not None or self.apply_limit(session):
            return
        if not session.preferences.value.autosave_enabled or self.clock() < self.due:
            return
        if session.waiting_save:
            return
        revision = context_saves.committed_revision(session)
        if revision in (session.saved_revision, self.last_revision):
            return
        self.due = self.clock() + self.interval
        self.submit(session)

    def configure(self, session: "Session") -> None:
        identity = (id(session), str(session.document.id), str(session.path))
        interval = session.preferences.value.autosave_minutes * 60
        if identity != self.identity or interval != self.interval:
            self.due = self.clock() + interval
            self.last_revision = None
        self.identity, self.interval = identity, interval

    def apply_limit(self, session: "Session") -> bool:
        limit = session.preferences.value.autosave_max_files
        if limit == self.applied_limit:
            return False
        if not self.store.directory.exists():
            self.applied_limit = limit
            return False
        self.enqueue(session, self.retention_job(limit), limit_check=True)
        self.applied_limit = limit
        return True

    def retention_job(self, limit: int) -> Job:
        return Job(
            "Apply autosave limit",
            frozenset(("@autosave-retention",)),
            lambda _: limit,
            lambda maximum, cancel: self.store.prune(maximum) if not cancel.is_set() else "",
            self.retention_completed,
            writes=False,
            kind="project_save",
            priority=-20,
            publish_during_edit=True,
        )

    def retention_completed(self, warning: str) -> None:
        self.error = warning
        if warning:
            self.notify({"warning": warning})

    def submit(self, session: "Session") -> None:
        self.enqueue(session, self.make_job(session))

    def enqueue(self, session: "Session", job: Job, *, limit_check: bool = False) -> None:
        job.cleanup = lambda state: self.finished(job, state, limit_check)
        self.job = job
        try:
            session.scheduler.submit(job)
        except Exception:
            self.job = None
            raise

    def make_job(self, session: "Session") -> Job:
        return Job(
            "Autosave recovery copy",
            frozenset(("@autosave:" + str(session.document.id),)),
            lambda _: self.capture(session),
            self.execute,
            self.completed,
            writes=False,
            priority=-20,
            kind="project_save",
            publish_during_edit=True,
            workload=lambda _: Workload(entities=len(session.document.entities)),
        )

    def capture(self, session: "Session") -> Capture:
        return (
            committed(session),
            session.resources.snapshot(),
            str(session.path or ""),
            session.preferences.value.autosave_max_files,
        )

    def execute(self, inputs: Capture, cancel: Event) -> dict[str, Any]:
        document, resources, origin, max_files = inputs
        return self.store.write(document, resources, origin, cancel, max_files)

    def completed(self, record: dict[str, Any]) -> None:
        self.last, self.error = record, record["warning"]
        self.last_revision = record["revision"]
        self.notify(record)

    def finished(self, job: Job, state: str, limit_check: bool = False) -> None:
        self.job = None
        if limit_check and state in ("cancelled", "obsolete"):
            self.applied_limit = None
        if state == "failed":
            self.error = job.error
            self.notify({"error": self.error})
