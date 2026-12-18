"""Geometry reachability across documents, history, jobs, and renderer leases."""

from typing import TYPE_CHECKING

from anthroforge.core.document import Document

from .resources import Resources, referenced

if TYPE_CHECKING:
    from .session import Session


def assets_used(document: Document) -> set[str]:
    return referenced(document)["meshes"]


def retained_documents(session: "Session") -> list[Document]:
    documents = [session.document, session.scheduler.checkpoint]
    documents.extend(entry.document for entry in session.history.entries)
    documents.extend(job.snapshot for job in session.scheduler.active_jobs if job.snapshot)
    if session.history.before:
        documents.append(session.history.before)
    documents.extend(session.contexts.documents())
    documents.extend(s.checkpoint for s in session.scheduler.scheduling_contexts.values())
    documents.extend(
        j.snapshot
        for s in session.scheduler.scheduling_contexts.values()
        for j in s.registry.active.values()
        if j.snapshot
    )
    return documents


def collect(session: "Session") -> None:
    session.contexts.prune()
    documents = retained_documents(session)
    if session.reachability.unchanged(documents, session.resources):
        return
    references = session.reachability.references(documents)
    groups = session.resources.__dataclass_fields__
    retained = {kind: set().union(*(keys[kind] for keys in references)) for kind in groups}
    for kind, used in session.resources.retain_dependencies(retained).items():
        catalogue = getattr(session.resources, kind)
        for key in tuple(catalogue):
            if key not in used:
                del catalogue[key]
    session.reachability.remember(session.resources)


class Reachability:
    """Retain reference sets only while their immutable documents have live owners."""

    def __init__(self) -> None:
        self.documents: dict[int, tuple[Document, dict[str, set[str]]]] = {}
        self._versions: tuple[tuple[int, int], ...] = ()
        self._owners: set[int] = set()

    def remember(self, resources: "Resources") -> None:
        self._versions = resources.versions()
        self._owners = set(self.documents)

    def unchanged(self, documents: list[Document], resources: "Resources") -> bool:
        return (
            self._versions == resources.versions()
            and self._owners == {id(doc) for doc in documents}
        )

    def references(self, documents: list[Document]) -> list[dict[str, set[str]]]:
        current = {id(document): document for document in documents}
        self.documents = {key: value for key, value in self.documents.items() if key in current}
        for key, document in current.items():
            if key not in self.documents:
                self.documents[key] = (document, referenced(document))
        return [entry[1] for entry in self.documents.values()]
