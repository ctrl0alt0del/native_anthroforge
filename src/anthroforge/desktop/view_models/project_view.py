"""ProjectView owns its QML-facing interaction and presentation contract."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot

from .. import controller_actions as actions
from .. import project_actions
from ..project_library import ProjectLibrary

if TYPE_CHECKING:
    from ..controller import Controller


class ProjectView(QObject):
    changed = Signal()
    saveChoiceRequested = Signal(str)
    extendedSaveRequested = Signal(str)
    discardRequested = Signal(str)
    closeReady = Signal()

    def __init__(self, controller: Controller) -> None:
        super().__init__(controller)
        self.controller = controller
        controller.changed.connect(self.changed)
        controller.saveChoiceRequested.connect(self.saveChoiceRequested)
        controller.extendedSaveRequested.connect(self.extendedSaveRequested)
        controller.discardRequested.connect(self.discardRequested)
        controller.closeReady.connect(self.closeReady)
        self._draining = False

    @Slot(result=bool)
    def prepareClose(self) -> bool:
        from anthroforge.application.scheduling_context import begin_shutdown

        if not self._draining:
            self._draining = True
            self.controller.timer.stop()
            for jobs in self.editor_jobs():
                jobs.timer.stop()
            begin_shutdown(self.controller.session.scheduler)
        if self.work_complete():
            return True
        QTimer.singleShot(25, self.poll_shutdown)
        return False

    def editor_jobs(self) -> tuple[Any, Any]:
        return self.controller.graph_editor.jobs, self.controller.skin_panel.chain_editor.jobs

    def work_complete(self) -> bool:
        tasks = self.controller.session.scheduler.all_active_jobs
        futures = [job.future for job in (*tasks, *self.editor_jobs())]
        return all(future is None or future.done() for future in futures)

    def poll_shutdown(self) -> None:
        if self.work_complete():
            self.closeReady.emit()
        else:
            QTimer.singleShot(25, self.poll_shutdown)

    @Property(str, notify=changed)
    def documentName(self) -> str:
        return self.controller.session.document.name

    @Property(str, notify=changed)
    def documentId(self) -> str:
        return str(self.controller.session.document.id)

    @Slot(str)
    def afterSave(self, action: Any) -> Any:
        self.after_save = action

    @Slot(str, str)
    def importGraph(self, path: Any, parent: Any) -> Any:
        result = self.controller.run("import", {"path": actions.local_path(path), "parent": parent})
        if result:
            self.controller.message = "Import queued. You can keep navigating and editing."

    @Slot(str, str)
    def saveProject(self, path: Any, policy: Any) -> Any:
        try:
            project_actions.save(self.controller, path, policy)
        except Exception as error:
            self.controller.message = str(error)
            self.controller.session.waiting_save = False
            self.controller.notify()

    @Slot()
    def cancelSaveWait(self) -> Any:
        for job in self.controller.session.scheduler.active_jobs:
            if job.active and "@document" in job.outputs:
                self.controller.session.scheduler.cancel_job(job.id)
        self.pending_save = ""
        self.after_save = None
        self.pending_document = None
        self.controller.session.waiting_save = False
        self.controller.notify()

    @Slot(str)
    def requestDocument(self, path: Any) -> Any:
        from anthroforge.application.mesh_fit.service import unfinished

        session = self.controller.session
        if session.document.revision != session.saved_revision or unfinished(session):
            self.controller.discardRequested.emit(path)
        else:
            self.replaceDocument(path)

    @Slot(str)
    def replaceDocument(self, path: Any) -> Any:
        try:
            project_actions.queue_document(self.controller, path)
        except ValueError as error:
            self.controller.message = str(error)
            self.controller.notify()

    @Slot()
    def newDocument(self) -> None:
        self.requestDocument("")

    def initialize(self) -> None:
        self.pending_save, self.pending_document = "", None
        self.temporary_locks = []
        self.after_save = None
        self.library = ProjectLibrary(self.controller)
