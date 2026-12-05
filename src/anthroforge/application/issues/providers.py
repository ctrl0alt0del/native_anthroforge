"""Current object checks; no geometry computation or automatic repairs."""

from collections.abc import Callable
from dataclasses import asdict, dataclass
from threading import Event
from typing import Any

from anthroforge.core.document import Document
from anthroforge.core.entities import SCP
from anthroforge.core.issues import Issue, evidence, fingerprint
from anthroforge.core.object_registry import kind
from anthroforge.core.results import Port, geometry_asset

from ..changes import DocumentChanges
from . import dependency_reports

GRAPH_FIELDS = frozenset(
    {"@membership", "parent", "follow", "deformers", "attachment", "curves"}
    | {"engine_settings", "bindings", "supports", "edit"}
)
EVALUATION_FIELDS = {
    "@membership",
    "generation",
    "result",
    "status",
    "error",
    "pose_revision",
    "diagnostics",
}


@dataclass(frozen=True)
class Provider:
    name: str
    scopes: Callable[[Document], set[str]]
    affected: Callable[[Document, DocumentChanges], set[str]]
    source: Callable[[Document, str], Any]
    check: Callable[[Document, str, Event], tuple[Issue, ...]]
    capture: Callable[[Document], Any] | None = None
    cancellation: Callable[[], Event] | None = None
    automatic: bool = True
    prepare: Callable[[Any], Any] | None = None


def item(document: Document, scope: str) -> Any:
    return document.registry.records.get(scope)


def entity_source(document: Document, scope: str) -> Any:
    value = item(document, scope)
    if value is None:
        return None
    result = value.result
    return (
        (value.generation, support_source(document, value)),
        result.revision,
        result.status,
        result.error,
        getattr(value, "status", ""),
        getattr(value, "error", ""),
        getattr(value, "pose_revision", 0),
        evaluation_findings(result, value),
    )


def evaluation_findings(result: Any, value: Any) -> Any:
    diagnostics = tuple(asdict(diagnostic) for diagnostic in getattr(value, "diagnostics", ()))
    return getattr(result, "pending", ()), diagnostics


def entity_scopes(document: Document) -> set[str]:
    return {"document", *document.registry.records}


def entity_changes(document: Document, changes: DocumentChanges) -> set[str]:
    rows = {**changes.entities, **changes.controls, **changes.objects}
    selected = {key for key, fields in rows.items() if fields & EVALUATION_FIELDS}
    graph = document.index.structure.dependencies
    selected.update(
        p.owner for key in tuple(selected) for p in graph.consumers.get(Port(key, "geometry"), ())
    )
    return entity_scopes(document) if "attachments_enabled" in changes.document else selected


def support_source(document: Document, value: Any) -> Any:
    if not isinstance(value, SCP):
        return None
    support = getattr(value, "parent", "")
    parent = document.index.entities.get(support)
    return (
        document.attachments_enabled,
        support,
        geometry_asset(parent),
        parent.result.revision if parent else 0,
    )


def finding(document: Document, scope: str, code: str, summary: str, **values: Any) -> Issue:
    return Issue(
        "evaluation.v1",
        scope,
        code,
        summary,
        target=scope,
        kind=kind(document.object(scope)),
        source=fingerprint(entity_source(document, scope)),
        **values,
    )


def evaluation(document: Document, scope: str, cancel: Event) -> tuple[Issue, ...]:
    value = item(document, scope)
    if value is None or cancel.is_set():
        return ()
    rows = list(evaluation_state(document, scope, value))
    rows.extend(pending_support(document, scope, value))
    rows.extend(missing_surface(document, scope, value))
    rows.extend(convergence(document, scope, value))
    return tuple(rows)


def convergence(document: Document, scope: str, value: Any) -> tuple[Issue, ...]:
    return tuple(
        convergence_issue(document, scope, d)
        for d in getattr(value, "diagnostics", ())
        if d.status == "ITERATION_LIMIT"
    )


def convergence_issue(document: Document, scope: str, d: Any) -> Issue:
    return finding(
        document,
        scope,
        "ITERATION_LIMIT_" + d.stage.upper(),
        "Tissue iteration limit reached",
        stage=d.stage,
        severity="warning",
        details=convergence_details(d),
        evidence=convergence_evidence(d),
    )


def convergence_details(d: Any) -> str:
    if d.stage == "rest":
        return (
            "Height smoothing reached its solver iteration limit. Published output passed "
            "independent optimality, constraint and geometry checks; settings were preserved."
        )
    return "Usable output is published; inspect convergence or increase the iteration budget."


def convergence_evidence(d: Any) -> Any:
    if d.stage == "rest":
        return evidence(
            iterations=d.iterations,
            violation=d.violation,
            stationarity=d.stationarity,
            complementarity_relative=d.complementarity_relative,
        )
    return evidence(
        iterations=d.iterations, final_change=d.final_change, volume_error=d.relative_volume_error
    )


def evaluation_state(document: Document, scope: str, value: Any) -> tuple[Issue, ...]:
    status = evaluation_status(value)
    if status is None:
        return ()
    code, summary, severity, details = status
    return (
        finding(
            document, scope, code, summary, stage="evaluation", severity=severity, details=details
        ),
    )


PENDING_STATUS = (
    "OUTPUT_PENDING",
    "Output needs recalculation",
    "info",
    "Last accepted output is retained.",
)


def evaluation_status(value: Any) -> tuple[str, str, str, str] | None:
    result = value.result
    if result.status == "unstacked" and result.error:
        return ("STACKING_FAILED", "Showing current unstacked tissue", "error", result.error)
    if result.status == "failed" or getattr(value, "status", "") == "failed":
        return (
            "EVALUATION_FAILED",
            "Calculation failed",
            "error",
            result.error or getattr(value, "error", ""),
        )
    if result.status == "pending" or getattr(value, "status", "") in ("edited", "stale"):
        return PENDING_STATUS
    return None


def pending_support(document: Document, scope: str, value: Any) -> tuple[Issue, ...]:
    pending = getattr(value.result, "pending", ())
    if not pending:
        return ()
    issue = finding(
        document,
        scope,
        "UPSTREAM_PENDING",
        "Using accepted upstream output",
        stage="dependencies",
        severity="info",
        related=pending,
        evidence=evidence(pending=list(pending)),
    )
    return (issue,)


def missing_surface(document: Document, scope: str, value: Any) -> tuple[Issue, ...]:
    if not isinstance(value, SCP):
        return ()
    support = getattr(value, "parent", "")
    if not support or value.attachment.parent_mode != "SURFACE_NEAREST":
        return ()
    if scope in document.index.entities and not document.attachments_enabled:
        return ()
    parent = document.index.entities.get(support)
    if parent is None or geometry_asset(parent):
        return ()
    return (surface_issue(document, scope, support),)


def surface_issue(document: Document, scope: str, support: str) -> Issue:
    return finding(
        document,
        scope,
        "ATTACHMENT_SURFACE_MISSING",
        "Attachment has no accepted surface",
        stage="attachment",
        severity="error",
        related=(support,),
        details="Evaluate the support or explicitly choose an object-origin attachment.",
    )


def graph_changes(document: Document, changes: DocumentChanges) -> set[str]:
    rows = (*changes.entities.values(), *changes.controls.values(), *changes.objects.values())
    return (
        {"document"}
        if {"attachments_enabled", "driving_shortcuts"} & changes.document
        or any(GRAPH_FIELDS & v for v in rows)
        else set()
    )


def builtins() -> tuple[Provider, ...]:
    return (
        Provider("evaluation.v1", entity_scopes, entity_changes, entity_source, evaluation),
        Provider(
            "dependencies.v1",
            lambda _: {"document"},
            graph_changes,
            lambda d, _: d.index.structure.dependencies,
            dependency_reports.check,
        ),
    )
