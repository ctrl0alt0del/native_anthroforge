"""The SCP graph editor window's model (specification §2, §9): one editor file with its own undo
history, its stage and selection, and the viewport scene.

Every edit runs a shared editor operation (graph_editor_actions); slow ones run on the worker.
A change that resets later work waits for the user's confirmation first (§3).
"""

from pathlib import Path
from typing import Any

from PySide6.QtCore import Property, QObject, QUrl, Signal, Slot

from anthroforge.application import graph_assets, graph_editor, graph_scp_file
from anthroforge.application import graph_preparation as prep
from anthroforge.application.graph_editor import EditorState, History, Session
from anthroforge.core.bone_resolution import face_target

from . import graph_editor_status as status
from .graph_editor_actions import ACTIONS
from .graph_editor_bones import BoneLink, applied_notice
from .graph_editor_gesture_state import GestureState
from .graph_editor_jobs import EditorJobs
from .graph_editor_picking import pick
from .graph_editor_scene import GRAPH, PREPARATION, SHAPE, EditorScene, View


class GraphEditorPanel(QObject):
    changed = Signal()
    sceneChanged = Signal()
    fileChanged = Signal()
    newRequested = Signal()  # New SCP from mesh in the main window: ask for the mesh.

    def __init__(self, controller: Any) -> None:
        super().__init__(controller)
        self.controller = controller
        self._open = False
        self.session: Session | None = None
        self.history: History | None = None
        self.path: Path | None = None
        self.saved: Any = None
        self.view, self.error, self.pending, self.applying = View(), "", None, None
        self.notice = ""  # The outcome of Add to document, shown until the next edit.
        self.bone = BoneLink(controller, self._concluded)  # `applying`: the document in flight.
        self.jobs = EditorJobs(self, self._finished)
        self.scene = EditorScene(controller.session.engine)
        self.gestures = GestureState(self)
        self._scene: dict[str, Any] = self.scene.project(None, self.view)

    @Slot(int, int, float, result=int)
    def targetVertices(self, vertices: int, faces: int, percent: float) -> int:
        return vertices - (faces - face_target(vertices, faces, percent)) // 2

    # Window ---------------------------------------------------------------------------------

    @Property(bool, notify=changed)
    def opened(self) -> bool:
        return self._open

    @Slot(bool)
    def setOpen(self, value: bool) -> None:
        self._open = bool(value)
        if not self._open:
            self.bone.release()
        self.changed.emit()

    @Slot()
    def startNewFromMesh(self) -> None:
        """New SCP from mesh (specification_052 Q14): open the editor and ask for the mesh."""
        self.setOpen(True)
        self.newRequested.emit()

    @Property("QVariantMap", notify=changed)
    def state(self) -> dict[str, Any]:
        current = self.current
        result = self._file_state(current)
        if current is not None:
            result.update(self._stage_state(current))
        return result

    @Property("QVariantMap", notify=sceneChanged)
    def sceneData(self) -> dict[str, Any]:
        return self._scene

    @property
    def current(self) -> EditorState | None:
        return None if self.history is None else self.history.current

    def _file_state(self, current: EditorState | None) -> dict[str, Any]:
        return dict(
            active=current is not None,
            busy=self.jobs.busy,
            busyLabel=self.jobs.label if self.jobs.busy else "",
            **self._outcome(current),
            fileName=self.path.name if self.path else "",
            dirty=current is not None and current.document is not self.saved,
            canUndo=bool(self.history and self.history.can_undo),
            canRedo=bool(self.history and self.history.can_redo),
            stage=self.view.stage,
            stages=status.stages(current),
            pending=self.pending and dict(action=self.pending[0], resets=list(self.pending[2])),
            gizmo=self.gestures.gizmo(current),
        )

    def _outcome(self, current: EditorState | None) -> dict[str, Any]:
        """The last failure, the last Add to document notice, and whether a bone can be added."""
        can_add = current is not None and current.document.graph is not None
        editing = self.bone.name
        outcome = dict(error=self.error, notice=self.notice, canAdd=can_add, editing=editing)
        return dict(outcome, canApply=bool(editing) and can_add)

    def _stage_state(self, current: EditorState) -> dict[str, Any]:
        residual = self.gestures.residual(current)
        pruned = len(self.scene.pruned_branches(current)) if current.built is not None else 0
        return dict(
            preparation=status.preparation(current, self.view, residual),
            graph=status.graph(current, self.view, pruned),
            shape=status.shape(current, self.view),
        )

    # Files ----------------------------------------------------------------------------------

    @Slot(str, float, bool)
    def newFromMesh(self, url: str, units: float, y_up: bool) -> None:
        self.bone.release()
        path, engine = Path(QUrl(url).toLocalFile()), self.controller.session.engine
        settings = prep.ImportSettings(units, y_up)
        self._start("New from mesh", lambda: (graph_editor.start(engine, path, settings), None))

    @Slot(str)
    def openFile(self, url: str) -> None:
        self.bone.release()
        path, engine = Path(QUrl(url).toLocalFile()), self.controller.session.engine
        self._start("Open", lambda: (graph_editor.open_file(engine, path), path))

    @Slot(result=bool)
    def save(self) -> bool:
        return self.path is not None and self._save_to(self.path)

    @Slot(str, result=bool)
    def saveAs(self, url: str) -> bool:
        path = Path(QUrl(url).toLocalFile())
        return self._save_to(path if path.suffix else path.with_suffix(".afgraph"))

    def _save_to(self, path: Path) -> bool:
        current = self.current
        if current is None:
            return False
        try:
            graph_editor.save(current, path)
        except (OSError, ValueError) as error:
            return self._fail(error)
        self.path, self.saved, self.error = path, current.document, ""
        self.changed.emit()
        return True

    @Slot(result=bool)
    def addToDocument(self) -> bool:
        """Bring the current bone into the main document as a graph SCP (specification_051 §3)."""
        current = self.current
        if current is None or current.document.graph is None:
            return False
        document = current.document
        name = graph_assets.bone_name(document, self._stem(document))
        arguments = dict(data=graph_scp_file.encode(document), name=name, parent=self._parent())
        added = self.controller.run("graph.add", arguments) is not None
        self.notice = f"Added {name} to the document." if added else ""
        self.error = "" if added else str(self.controller.message)
        self.changed.emit()
        return added

    @Slot(str, result=bool)
    def editEntity(self, entity: str) -> bool:
        """Edit in graph editor (specification_052 Q5): open a document bone, held until closed."""
        try:
            started = self.bone.open(entity)
        except ValueError as error:
            return self._fail(error)
        self.setOpen(True)
        self._opened(started, None)
        self.saved = started[1].document
        self.changed.emit()
        return True

    @Slot(result=bool)
    def applyToDocument(self) -> bool:
        """Write the editor's bone back to the held document bone as one undoable change."""
        current = self.current
        if current is None or not self.bone.entity or current.document.graph is None:
            return False
        self.applying, self.notice, self.error = current.document, "", ""
        self.bone.apply(current.document)  # Concludes at once unless a review is needed.
        if self.applying is not None:
            self.notice = "Review the bindings the new surface breaks."
            self.changed.emit()
        return self.saved is current.document

    def _concluded(self, outcome: dict[str, Any]) -> None:
        """An Apply's outcome: applied with its report, refused, or canceled."""
        document, self.applying = self.applying, None
        if document is None:
            return
        report = outcome.get("report")
        self.saved = document if report is not None else self.saved
        self.notice = applied_notice(self.bone.name, report) if report is not None else ""
        self.error = "" if report is not None else str(outcome.get("error", ""))
        self.changed.emit()

    def _stem(self, document: Any) -> str:
        return self.path.stem if self.path else Path(document.inputs.file_name).stem

    def _parent(self) -> str:
        """The SCP selected in the main window, if any; the document picks its root otherwise."""
        selected, document = (
            self.controller.selection_view.selectedId,
            self.controller.session.document,
        )
        return selected if selected in document.index.entities else ""

    @Slot()
    def closeFile(self) -> None:
        self.bone.release()
        self.session = self.history = self.path = self.saved = None
        self.view, self.error, self.pending = View(), "", None
        self.fileChanged.emit()
        self._publish()

    # History --------------------------------------------------------------------------------

    @Slot()
    def undo(self) -> None:
        if self.history is not None and not self.jobs.busy:
            self.history.undo()
            self._after_history()

    @Slot()
    def redo(self) -> None:
        if self.history is not None and not self.jobs.busy:
            self.history.redo()
            self._after_history()

    def _after_history(self) -> None:
        if self.current is not None:
            self.view.stage = self._available_stage(self.current)
        self.view.selection = None
        self.gestures.cancel()
        self._publish()

    # Stages and actions ---------------------------------------------------------------------

    @Slot(str)
    def setStage(self, stage: str) -> None:
        if stage in (PREPARATION, GRAPH, SHAPE) and status.stages(self.current).get(stage):
            self.gestures.cancel()
            self.view.stage, self.view.selection = stage, None
            self._publish()

    @Slot(str, "QVariantMap")
    def request(self, name: str, args: dict[str, Any]) -> None:
        """Run an action, after confirmation when it would reset later work."""
        current, action = self.current, ACTIONS.get(name)
        if current is None or action is None or self.jobs.busy:
            return
        resets = action.resets(current, args)
        if resets:
            self.pending = (name, dict(args), resets)
            self.changed.emit()
            return
        self._run(name, args)

    @Slot()
    def confirm(self) -> None:
        if self.pending is not None:
            name, args, _ = self.pending
            self.pending = None
            self._run(name, args)

    @Slot()
    def cancelPending(self) -> None:
        self.pending = None
        self.gestures.cancel()
        self._publish()

    def _run(self, name: str, args: dict[str, Any]) -> None:
        current, session, action = self.current, self.session, ACTIONS[name]
        if current is None or session is None:
            return
        if action.slow:
            self._start(name, lambda: action.run(session, current, args))
            return
        try:
            self._push(action.run(session, current, args))
        except ValueError as error:
            self._fail(error)

    def _start(self, label: str, work: Any) -> None:
        self.error = ""
        if self.jobs.start(label, work):
            self.changed.emit()

    def _finished(self, label: str, result: Any, error: BaseException | None) -> None:
        if error is not None:
            self._fail(error)
        elif label in ("New from mesh", "Open"):
            self._opened(*result)
        else:
            self._push(result, entered=label == "extract")

    def _opened(self, started: tuple[Session, EditorState], path: Path | None) -> None:
        self.session, state = started
        self.history, self.path = History(state), path
        self.saved = state.document if path is not None else None
        self.view, self.pending = View(stage=self._first_stage(state)), None
        self.fileChanged.emit()
        self._publish()

    def _first_stage(self, state: EditorState) -> str:
        return SHAPE if state.document.shape is not None else PREPARATION

    def _push(self, state: EditorState, entered: bool = False) -> None:
        """A gesture's result; extraction moves on to the Graph stage."""
        if self.history is None:
            return
        self.history.push(state)
        self.notice = ""
        self.gestures.cancel()
        self.view.selection = self._kept_selection(state)
        self.view.stage = GRAPH if entered else self._available_stage(state)
        self._publish()

    def _available_stage(self, state: EditorState) -> str:
        return self.view.stage if status.stages(state).get(self.view.stage) else PREPARATION

    def _kept_selection(self, state: EditorState) -> tuple[str, int] | None:
        """Shape edits keep the selected control; graph changes renumber it."""
        selection = self.view.selection
        return selection if self.view.stage == SHAPE and state.built is not None else None

    def _fail(self, error: BaseException) -> bool:
        self.error = str(error)
        self.gestures.cancel()
        self._publish()
        return False

    def _publish(self) -> None:
        self._scene = self.scene.project(self.current, self.view)
        self.sceneChanged.emit()
        self.changed.emit()

    # Selection ------------------------------------------------------------------------------

    @Slot("QVariantList", "QVariantList", float, result=bool)
    def pick(self, origin: list[float], direction: list[float], pixel: float) -> bool:
        kinds = {GRAPH: ("control", "branch", "pruned"), SHAPE: ("control",)}.get(self.view.stage)
        if kinds is None or self.current is None:
            return False
        self.view.selection = pick(self.scene.picking, origin, direction, pixel, kinds)
        self._publish()
        return self.view.selection is not None

    @Slot()
    def clearSelection(self) -> None:
        self.view.selection = None
        self._publish()

    @Slot(bool)
    def setReflection(self, on: bool) -> None:
        self.view.reflection = bool(on)
        self._publish()

    @Property(QObject, constant=True)
    def gesture(self) -> QObject:
        return self.gestures

    def close(self) -> None:
        self.jobs.close()
