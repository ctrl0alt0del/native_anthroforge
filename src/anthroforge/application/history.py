"""Undo steps own revision membership; frozen historical snapshots never mutate."""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from anthroforge.core.document import Document


@dataclass
class Entry:
    document: Document
    versions: set[int] = field(default_factory=set)
    replay: Callable[[], Any] | None = None
    restarts: list[Callable[[], Any]] = field(default_factory=list)
    paintings: tuple[Any, ...] = ()
    imports: tuple[Any, ...] = ()
    pending_authored: dict[int, Callable[[], Any]] = field(default_factory=dict)


class History:
    def __init__(self, document: Document) -> None:
        self.entries = [Entry(document, {document.revision})]
        self.cursor = 0
        self.paintings: tuple[Any, ...] = ()
        self.imports: tuple[Any, ...] = ()
        self.before: Document | None = None
        self.versions: set[int] = set()

    def begin(self, document: Document) -> None:
        if self.before is not None:
            raise ValueError("An editing transaction is already active.")
        self.before, self.versions = document, set()

    def observe(self, document: Document) -> None:
        if self.before is not None:
            self.versions.add(document.revision)
        else:
            self.entries[self.cursor].document = document
            self.entries[self.cursor].versions.add(document.revision)

    def commit(self, document: Document, replay: Callable[[], Any] | None = None) -> None:
        if self.before is None:
            raise ValueError("No editing transaction is active.")
        current = self.entries[self.cursor]
        changed = self.paintings != current.paintings or self.imports != current.imports
        if document != self.before or changed:
            self.entries = self.entries[: self.cursor + 1]
            versions = self.versions | {document.revision}
            entry = Entry(document, versions, replay,
                          paintings=self.paintings, imports=self.imports)
            self.entries.append(entry)
            self.cursor += 1
        self.before, self.versions = None, set()

    def cancel(self) -> Document:
        if self.before is None:
            raise ValueError("No editing transaction is active.")
        self.paintings = self.entries[self.cursor].paintings
        self.imports = self.entries[self.cursor].imports
        document = self.before
        self.before, self.versions = None, set()
        return document

    def navigate(self, direction: int) -> Document:
        if self.before is not None:
            raise ValueError("Finish the current edit before navigating history.")
        target = self.cursor + direction
        if target < 0 or target >= len(self.entries):
            raise ValueError("No further history in that direction.")
        self.cursor = target
        self.paintings = self.entries[target].paintings
        self.imports = self.entries[target].imports
        return self.entries[target].document

    def surviving(self) -> set[int]:
        versions = set().union(*(e.versions for e in self.entries[: self.cursor + 1]))
        return versions | self.versions

    def replay(self) -> None:
        entry = self.entries[self.cursor]
        callback = entry.replay
        if callback is not None:
            callback()
        callbacks, entry.restarts = entry.restarts, []
        for restart in callbacks:
            restart()

    def recover(self) -> None:
        for callback in tuple(self.entries[self.cursor].pending_authored.values()):
            callback()
