"""Accepted-result provenance shared by meshes, paths and future evaluated outputs."""

from dataclasses import replace
from typing import Any

from anthroforge.core.document import Document
from anthroforge.core.results import EvaluationResult, Port
from anthroforge.core.tissue_revisions import PHASES
from anthroforge.core.tissues import TissueVCP

from .construction_policy import revision, revisions


def source_current(document: Any, port: Port, result: Any) -> bool:
    if not getattr(result, "asset", "") or result.error:
        return False
    if result.authored_revision != document.object(port.owner).construction_revision:
        return False
    return reads_current(document, port, result)


def reusable_mesh(session: Any, port: Port, result: EvaluationResult) -> bool:
    if result.status != "ready" or result.pending or result.error:
        return False
    if not result.asset or result.asset not in session.assets:
        return False
    if result.authored_revision != revision(session.document, port).authored:
        return False
    return reads_current(session.document, port, result)


def reads_current(document: Document, port: Port, result: Any) -> bool:
    for read in result.inputs:
        current = revision(document, Port(read.owner, read.output))
        if (read.owner, read.output) == (port.owner, port.output):
            current = replace(current, accepted=read.accepted)
        if current != read:
            return False
    return True


def matches(source: Document, result: EvaluationResult) -> bool:
    ports = {Port(value.owner, value.output) for value in result.inputs}
    try:
        return revisions(source, ports) == result.inputs
    except ValueError:
        return False


def input_pending(source: Document, port: Port) -> bool:
    record = source.registry.records.get(port.owner)
    if record is None:
        return False
    if port.output in ("pose", "local_pose"):
        return getattr(record, "status", "ready") in ("stale", "edited", "pending")
    if isinstance(record, TissueVCP):
        return port.output in PHASES and getattr(record, port.output + "_result").status == "pending"
    return getattr(getattr(record, "result", None), "status", "") == "pending"


def accepted_result(source: Document, item: Any, inputs: set[Port], key: str,
                    required: set[Port] | None = None) -> EvaluationResult:
    prerequisites = inputs if required is None else required
    owners = {port.owner for port in prerequisites if port.owner != item.id and input_pending(source, port)}
    pending = tuple(key for key in source.registry.records if key in owners) if owners else ()
    return EvaluationResult(
        key,
        item.result.revision + 1,
        item.construction_revision,
        revisions(source, inputs),
        pending,
    )
