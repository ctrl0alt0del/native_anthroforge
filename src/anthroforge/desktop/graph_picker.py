"""The graph-control eyedropper (architecture_052 §5, `PickerService`): one request at a time
shows the graphs it needs, takes the next control picked on its owner and runs the request's
command with that control. Esc cancels; the graphs shown before the request come back.

Joint fields use it (Parent node, Child node); hook follow and the hook panel can use the same
contract.
"""

from dataclasses import dataclass
from typing import Any

from PySide6.QtCore import Property, QObject, Signal, Slot


@dataclass(frozen=True)
class PickRequest:
    owner: str  # The SCP whose control is wanted.
    command: str
    arguments: dict[str, Any]
    field: str  # The argument that receives the picked control's key text.
    restore: tuple[str, ...]  # The graphs shown before the request.


class GraphPicker(QObject):
    changed = Signal()

    def __init__(self, controller: Any) -> None:
        super().__init__(controller)
        self.controller = controller
        self.request: PickRequest | None = None

    @Property(bool, notify=changed)
    def active(self) -> bool:
        return self.request is not None

    @Property(str, notify=changed)
    def field(self) -> str:
        return self.request.field if self.request else ""

    @Slot(str, str, "QVariantMap", str, "QVariantList")
    def start(self, owner: str, command: str, arguments: Any, field: str, shown: Any) -> None:
        """Pick a control of owner; shown lists the SCPs whose graphs to show meanwhile."""
        self.cancel()
        display = self.controller.graph_display
        self.request = PickRequest(owner, command, dict(arguments), field, tuple(display.shown))
        display.show([*display.shown, *(e for e in shown if e not in display.shown)])
        self.changed.emit()

    @Slot()
    def cancel(self) -> None:
        if self.request is None:
            return
        restore, self.request = self.request.restore, None
        self.controller.graph_display.show(list(restore))
        self.changed.emit()

    def offer(self, hit: tuple[str, str] | None) -> bool:
        """Take a picked control if it belongs to the request's owner; True when consumed."""
        request = self.request
        if request is None or hit is None or hit[0] != request.owner:
            return False
        self.cancel()
        self.controller.run(request.command, {**request.arguments, request.field: hit[1]})
        return True
