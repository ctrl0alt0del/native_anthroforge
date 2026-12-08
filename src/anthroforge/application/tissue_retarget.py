"""Review tissue source changes through owned native evaluation and shared publication."""

from dataclasses import replace
from functools import partial
from typing import Any

from anthroforge.core import guide_support, tissue_policy
from anthroforge.core.results import Port
from anthroforge.core.tissue_revisions import PHASES
from anthroforge.core.tissues import TissueVCP

from . import (
    previews,
    reconciliation,
    replacement_assessments,
    replacement_status,
    tissue_tasks,
)
from . import tissue_retarget_evaluation as evaluation
from . import tissue_retarget_policy as policy
from .replacement_reviews import bundle, install_records
from .tissue_operations import tissue

SLOT = "tissue_retarget"


def options(session: Any, target: str) -> list[dict[str, Any]]:
    item = session.document.object(target)
    if not isinstance(item, TissueVCP):
        raise ValueError("Choose a Tissue to inspect its construction choices.")
    return [
        dict(
            id=source.id,
            name=source.name,
            kind=type(source).__name__,
            current=source.id == item.source,
        )
        for source in session.document.objects
        if tissue_policy.guided(source)
    ]


def assess(session: Any, target: str, source: str) -> Any:
    replacement_status.assess(session, SLOT, target).require()
    item = tissue(session, target)
    original = guide_support.support(session.document, item)
    if original != guide_support.identity(session.document.object(source)):
        raise ValueError("Use Move to layer to change a tissue's support layer.")
    tissue_policy.domain(session.document.object(source))
    if item.source == source:
        return dict(state="unchanged", target=target)
    worker = partial(compute, session, target, source)
    workload = partial(tissue_tasks.workload, session, target, "base")
    return replacement_assessments.start(
        session, SLOT, target, worker, "tissue_source_replace", workload, source
    )


def compute(session: Any, target: str, source: str, payload: Any, cancel: Any) -> Any:
    document, resources = payload
    before = resources.snapshot()
    original = document.object(target)
    edits = policy.Edits(target)
    item = policy.prepare(original, document.object(source), document.registry.records, edits)
    context = evaluation.Assessment(
        session.engine, document, document, resources, item, edits, cancel.handle
    )
    context.evaluate()
    return completed(context, before)


def completed(context: evaluation.Assessment, before: Any) -> Any:
    target = context.item.id
    matching = evaluation.matching_final(context)
    triggers = reconciliation.replaced(matching)
    bindings = reconciliation.assess(context.original, target, triggers)
    entities, objects = recaptured(context, bindings)
    objects = {**objects, target: context.item}
    changes = tuple((*context.edits.rows, *bindings))
    value = bundle(
        context.original, target, entities, objects, before, context.resources, changes, matching
    )
    return replace(value, prepared=frozenset(Port(target, p) for p in PHASES))


def status(session: Any) -> dict[str, Any]:
    return replacement_assessments.status(session, SLOT)


def apply(session: Any, token: str, approved: list[str] | None = None) -> str:
    value, candidate = replacement_assessments.require(session, SLOT, token, approved or [])
    tissue(session, value.target)
    for name in candidate.resources.__dataclass_fields__:
        getattr(session.resources, name).update(getattr(candidate.resources, name))
    install_records(session, candidate)
    target = value.target
    previews.cancel(session, SLOT)
    return str(target)


def cancel(session: Any) -> None:
    previews.cancel(session, SLOT)


def recaptured(context: evaluation.Assessment, bindings: Any) -> Any:
    inputs = reconciliation.Recapture(
        context.engine, context.original, context.document, context.resources, context.cancel
    )
    return reconciliation.recapture(inputs, context.item.id, bindings)
