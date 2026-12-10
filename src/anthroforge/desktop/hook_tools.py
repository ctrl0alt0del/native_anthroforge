"""The hook tools of the workbench (specification_052 §6, Q32, Q44, Q45).

One view model serves the bottom-bar hook tool, the Hooks section of the SCP, Curve and Point
inspectors and the hook inspector: the selection's hookable elements, every hook with whether
it already binds them, the hooks bound to the selected object, and the selected hook's own
bindings. The queries are `hook_queries`; edits are the `hook.*` commands.
"""

from typing import Any

from PySide6.QtCore import Property, QObject, Signal, Slot

from anthroforge.application import hook_queries as queries


class HookTools(QObject):
    changed = Signal()

    def __init__(self, controller: Any) -> None:
        super().__init__(controller)
        self.controller = controller
        self._key: Any = None
        self._elements: list[Any] = []
        self._rows: dict[str, list[dict[str, Any]]] = dict(hooks=[], bound=[], own=[])

    @Property("QVariantList", notify=changed)
    def elements(self) -> list[dict[str, str]]:
        """The selection's hookable elements, as `hook.*` command arguments."""
        return [dict(kind=e.kind, target=e.target, part=e.part) for e in self._elements]

    @Property(str, notify=changed)
    def subject(self) -> str:
        return queries.subject(self.controller.session.document, self._elements)

    @Property("QVariantList", notify=changed)
    def hooks(self) -> list[dict[str, Any]]:
        return self._rows["hooks"]

    @Property("QVariantList", notify=changed)
    def bound(self) -> list[dict[str, Any]]:
        return self._rows["bound"]

    @Property("QVariantList", notify=changed)
    def hookElements(self) -> list[dict[str, Any]]:
        return self._rows["own"]

    @Slot(str)
    def create(self, name: str) -> None:
        """A new hook on the selection's elements, then selected so it can be moved."""
        result = self.controller.run("hook.create", dict(elements=self.elements, name=name))
        if isinstance(result, str):
            self.controller.selection = result

    @Slot(str)
    def link(self, hook: str) -> None:
        self.controller.run("hook.link", dict(control=hook, elements=self.elements))

    def synchronize(self) -> None:
        session, selected = self.controller.session, self.controller.selection
        control = self.controller.graph_display.selected
        components = self.selected_components()
        key = (session.document, selected, control, tuple(map(repr, components)))
        if key == self._key:
            return
        self._key = key
        self.refresh(session.document, selected, control, components)
        self.changed.emit()

    def refresh(self, document: Any, selected: str, control: Any, components: list[Any]) -> None:
        self._elements = queries.selection_elements(document, selected, control, components)
        item = document.index.controls.get(selected)
        self._rows = dict(
            hooks=queries.hook_rows(document, self._elements),
            bound=queries.bound_rows(document, selected),
            own=queries.element_rows(document, item) if item is not None else [],
        )

    def selected_components(self) -> list[Any]:
        authoring = getattr(self.controller, "authoring", None)  # Created after the tools.
        lookup = getattr(authoring, "_component_lookup", {})
        return [lookup[key] for key in getattr(authoring, "selection", ()) if key in lookup]
