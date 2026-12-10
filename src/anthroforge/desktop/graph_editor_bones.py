"""The graph editor's link to a document bone (specification_052 §4, Q5, Q18): Edit in graph editor
opens and holds it, Apply writes the editor's document back, and closing or opening anything
else releases it."""

from typing import Any

from anthroforge.application import graph_editing, graph_scp_file


class BoneLink:
    def __init__(self, controller: Any, concluded: Any) -> None:
        """`concluded` receives each Apply's outcome, at once or after its review."""
        self.controller = controller
        self.entity = ""  # The held document bone; empty for a file or a new bone.
        controller.graph_replacement.concluded.connect(concluded)

    @property
    def name(self) -> str:
        document = self.controller.session.document
        held = self.entity and document.index.entities.get(self.entity)
        return held.name if held else ""

    def open(self, entity: str) -> Any:
        """The editor session and state of the bone, now held; releases any other bone first."""
        self.release()
        started = graph_editing.open_state(self.controller.session, entity)
        self.entity = entity
        return started

    def apply(self, document: Any) -> None:
        """Apply, reviewed first when it would break surface dependents; the outcome arrives as
        `graph_replacement.concluded`."""
        data = graph_scp_file.encode(document)
        self.controller.graph_replacement.submit(self.entity, data)

    def release(self) -> None:
        if self.controller.graph_replacement.active:
            self.controller.graph_replacement.cancel()
        if self.entity:
            self.controller.run("graph.release", dict(entity=self.entity))
        self.entity = ""


def applied_notice(name: str, report: dict[str, Any]) -> str:
    """What Apply changed beyond the graph, so nothing is dropped or rejoined silently."""
    lines = [f"Applied to {name}."]
    if report.get("dropped"):
        lines.append(f"Dropped the values of nodes it lacks: {', '.join(report['dropped'])}.")
    return " ".join([*lines, *report.get("rejoined", ())])
