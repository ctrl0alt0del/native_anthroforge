"""Shared explicit evaluation request, independent of command dispatch."""

from typing import TYPE_CHECKING

from anthroforge.core.membranes import DirectMembrane
from anthroforge.core.results import Port
from anthroforge.core.tissue_revisions import PHASES
from anthroforge.core.tissues import TissueVCP

from . import construction_tasks, evaluation, guide_layers, output_tasks
from .evaluation_results import reusable_mesh

if TYPE_CHECKING:
    from .session import Session


def defer_membrane_tissue(session: "Session", item: object) -> bool:
    if not isinstance(item, TissueVCP):
        return False
    source = session.document.registry.authored.get(item.source)
    if not isinstance(source, DirectMembrane):
        return False
    if not guide_layers.current(session.document, session.resources, source.support_layer):
        return True
    if construction_tasks.refresh_geometry(session, source):
        return False
    return all(
        reusable_mesh(session, Port(item.id, phase), getattr(item, phase + "_result"))
        for phase in PHASES
    )


def refresh_outputs(session: "Session") -> set[str]:
    items = session.document.registry.authored.values()
    return {item.id for item in items if not defer_membrane_tissue(session, item)}


def evaluate(session: "Session", entities: list[str] | None = None) -> str:
    targets = (
        set(entities) if entities is not None else {item.id for item in session.document.entities}
    )
    outputs = set(entities) if entities is not None else refresh_outputs(session)
    output_tasks.schedule(session, outputs, explicit=True)
    construction_tasks.evaluate(session, entities)
    captures = {
        item.id
        for item in session.document.entities
        if item.status == "edited" or not item.attachment.binding
    }
    job = evaluation.request(session, targets & session.document.index.entities.keys(), captures)
    session.skin_pipeline.evaluate()
    return job
