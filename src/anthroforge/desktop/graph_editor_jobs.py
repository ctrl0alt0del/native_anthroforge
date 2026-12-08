"""One worker for the graph SCP editor's slow operations (import, MCS, surface rebuilds).

Work runs on owned inputs (immutable editor states) and its result is delivered on the UI thread,
so QML never waits on native computation. One job runs at a time; the window is busy meanwhile.
"""

from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any

from PySide6.QtCore import QObject, QTimer

Done = Callable[[str, Any, BaseException | None], None]


class EditorJobs(QObject):
    def __init__(self, parent: QObject, done: Done) -> None:
        super().__init__(parent)
        self.executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="graph-editor")
        self.future: Future[Any] | None = None
        self.label, self.done = "", done
        self.timer = QTimer(self)
        self.timer.setInterval(15)
        self.timer.timeout.connect(self.poll)

    @property
    def busy(self) -> bool:
        return self.future is not None

    def start(self, label: str, work: Callable[[], Any]) -> bool:
        if self.future is not None:
            return False
        self.label, self.future = label, self.executor.submit(work)
        self.timer.start()
        return True

    def poll(self) -> None:
        future = self.future
        if future is None or not future.done():
            return
        self.future = None
        self.timer.stop()
        error = future.exception()
        self.done(self.label, None if error else future.result(), error)

    def close(self) -> None:
        self.timer.stop()
        self.executor.shutdown(wait=True)
