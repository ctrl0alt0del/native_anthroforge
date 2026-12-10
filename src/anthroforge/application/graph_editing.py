"""Edit in graph editor (specification_052 §4, Q5, Q18; architecture_052 A6).

Opening a document bone joins its asset and construction into an editor state and holds the
bone, so other commands cannot edit it meanwhile. Apply brings the editor's document back as one
undoable change: a Graph- or Shape-stage result changes only the construction; a Prepare-stage
result (a new raw graph) also gives the bone a new asset. Release drops the hold.
"""

from dataclasses import replace
from threading import Event
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from . import graph_assets, graph_constructions, graph_editor, graph_operations, graph_skin_cache
from . import graph_proposals as proposals
from . import graph_scp as scp

if TYPE_CHECKING:
    from .session import Session


def open_state(
    session: "Session", entity: str
) -> tuple[graph_editor.Session, graph_editor.EditorState]:
    """The editor session and state of a document bone, and the bone held."""
    document = joined_document(session, session.editable(entity))
    source = graph_editor.embedded_source(session.engine, document.inputs)
    editor = graph_editor.Session(session.engine, source)
    state = graph_editor.derive(editor, document)
    session.graph_holds.add(entity)
    return editor, state


def joined_document(session: "Session", item: Any) -> scp.GraphScp:
    """The bone's asset document carrying its construction."""
    value = proposals.construction(item)
    asset = session.assets[item.primitive.source]
    built = graph_skin_cache.built(session.engine, asset, value)
    rest = graph_skin_cache.rest(session.engine, asset, value)
    source = graph_skin_cache.source(asset)
    return graph_constructions.editor_document(source, value, rest, built)


def apply(session: "Session", entity: str, data: bytes) -> dict[str, Any]:
    """The editor's document back into the held bone, as one undoable change. A change that
    reshapes the bone and would break surface dependents is assessed first
    (`graph_replacement`)."""
    if entity not in session.graph_holds:
        raise ValueError("Open the bone in the graph editor before applying to it.")
    item = session.editable(entity)
    proposal = proposals.applied(session, item, data)
    proposals.require_reviewed(session, item, proposal)
    if proposal.rebuilt:
        session.replace_entities({entity: with_new_asset(session, entity, data, item.name)})
    previous = item if proposal.rebuilt else None
    return graph_operations.install(session, entity, proposal.value, previous)


def release(session: "Session", entity: str) -> None:
    session.graph_holds.discard(entity)


def with_new_asset(session: "Session", entity: str, data: bytes, name: str) -> Any:
    """The bone reading a new asset baked from the document (Replace source in place)."""
    asset = graph_assets.graph_asset(session.engine, data, name + graph_assets.EXTENSION, Event())
    key = str(uuid4())
    session.assets[key] = asset
    item = session.document.entity(entity)
    return replace(item, primitive=replace(proposals.primitive(item), source=key))
