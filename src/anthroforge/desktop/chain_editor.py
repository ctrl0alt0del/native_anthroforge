"""Background graph station queries for the guide contributor editor."""
from functools import partial

from PySide6.QtCore import QObject, Signal, Slot

from anthroforge.application import guide_chain_geometry, guide_chain_operations, inspection_context

from .graph_editor_jobs import EditorJobs
from .values import qml


class ChainEditor(QObject):
    ready = Signal(str, "QVariantMap", str)

    def __init__(self, controller):
        super().__init__(controller)
        self.controller = controller
        self.jobs = EditorJobs(self, self.complete)
        self.pending = None
        self.serial = 0

    @Slot(str, str, result=str)
    def detect(self, member, root):
        snapshot = inspection_context.capture(self.controller.session)
        self.serial += 1
        job = partial(guide_chain_operations.options, snapshot, member, root)
        self.pending = (str(self.serial), job)
        self.dispatch()
        return str(self.serial)

    def dispatch(self):
        if self.pending and self.jobs.start(*self.pending):
            self.pending = None

    @Slot("QVariantMap", "QVariantList", result="QVariantList")
    def axis(self, options, keys):
        bones = {b["key"]: (b["start"], b["end"]) for b in options["bones"]}
        try:
            points = guide_chain_geometry.axis(bones, keys)
        except ValueError:
            return []
        xy = points[:, :3] @ list(zip(*options["basis"], strict=True))
        return [[x, y, t] for (x, y), t in zip(xy.tolist(), points[:, 3].tolist(), strict=True)]

    def complete(self, token, data, error):
        if token == str(self.serial):
            self.ready.emit(token, qml(data or {}), str(error) if error else "")
        self.dispatch()
