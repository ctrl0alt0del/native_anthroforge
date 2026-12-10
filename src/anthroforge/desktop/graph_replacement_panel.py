"""The graph editor's Apply (specification_052 Q15, plan C8): an edit that reshapes the bone and
would break surface dependents is reviewed in the shared replacement dialog; any other applies at
once through `graph.apply`. Each Apply ends in one `concluded` outcome for the editor."""

from typing import Any

from PySide6.QtCore import Signal, Slot

from .replacement_panel import ReplacementPanel


class GraphReplacementPanel(ReplacementPanel):
    concluded = Signal("QVariantMap")  # {"report": ...} once applied, else {"error": ...}

    def __init__(self, controller: Any) -> None:
        heading = "Apply graph changes"
        super().__init__(controller, "graph_replacement", "graph.replace", heading, "Apply changes")

    def submit(self, entity: str, data: bytes) -> None:
        self.target = entity
        self.begin(dict(entity=entity, data=data))

    def begin(self, arguments: dict[str, Any]) -> None:
        """Assess; an edit with nothing to review applies at once."""
        self.arguments, self.signature = arguments, None
        result = self.controller.run(self.prefix + ".assess", arguments)
        self.active = bool(result) and result.get("state") != "unchanged"
        if result is None:
            self.conclude(None, str(self.controller.message))
        elif not self.active:
            report = self.controller.run("graph.apply", arguments)
            self.conclude(report, "" if report is not None else str(self.controller.message))
        self.synchronize()

    def applied(self, result: Any) -> None:
        self.conclude(result)

    def respond(self, state: dict[str, Any]) -> None:
        super().respond(state)
        if state["state"] in ("failed", "cancelled", "obsolete"):
            self.conclude(None, state["error"] or "The assessment was canceled.")

    @Slot()
    def cancel(self) -> None:
        super().cancel()
        self.conclude(None, "Apply canceled.")

    def conclude(self, report: Any, error: str = "") -> None:
        outcome = dict(report=report) if report is not None else dict(error=error)
        self.concluded.emit(outcome)
