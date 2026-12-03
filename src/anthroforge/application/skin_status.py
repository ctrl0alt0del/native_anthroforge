"""Read-only skin eligibility shared by desktop consumers and application operations."""

import json
from dataclasses import asdict, dataclass
from typing import Any

from anthroforge.core import skin_sources
from anthroforge.core.results import Port

from . import skin_state_inputs
from .construction_policy import revisions
from .operation_status import Eligibility
from .service_lifecycle import Event, Service


def attach(session: Any) -> Service:
    if not hasattr(session, "skin_status"):
        session.skin_status = SkinStatusProvider(session)
    session.skin_status.changed()
    return Service("skin_status", ((Event.DOCUMENT_CHANGED, session.skin_status.changed),))


@dataclass(frozen=True)
class Status:
    document_revision: int
    skin_revision: int
    reference: str
    final_revision: int
    operations: dict[str, Eligibility]


def allowed(reason: str, warnings: tuple[str, ...] = ()) -> Eligibility:
    return Eligibility(not reason, reason, warnings if not reason else ())


def assess(document: Any, resources: Any) -> Status:
    skin = document.skin
    actions = creation(document, resources) | operational(document, resources)
    return Status(document.revision, skin.revision, skin.reference, skin.final.revision, actions)


def creation(document: Any, resources: Any) -> dict[str, Eligibility]:
    skin = document.skin
    requirement = skeletal_requirement(document, resources)
    build = draft_reason(document) or requirement
    topology = "" if document.guiding_surface.layers[-1].stage.asset in resources.meshes else "Build a skin envelope first."
    reference_asset = skin.pending_topology.asset or skin.topology.asset
    reference = "" if reference_asset in resources.meshes else "Build skin topology first."
    return dict(
        build=allowed(build),
        scp_guide=allowed(requirement),
        envelope=allowed(build),
        topology=allowed(topology or requirement),
        reference=allowed(reference or pending_reason(document) or requirement),
    )


def skeletal_requirement(document: Any, resources: Any) -> str:
    from . import guiding_surface

    sources = guiding_surface.skeletal_sources(document)
    return guiding_surface.collapsed_source(document, sources, resources) if sources else "Add SCP geometry first."


def draft_reason(document: Any) -> str:
    sources = skin_sources.contributors(document)
    if not sources:
        return "Add SCP or tissue geometry first."
    from .skin_evaluation import BUILDERS

    key = document.guiding_surface.draft_settings.backend
    if key not in BUILDERS:
        return f"The selected draft builder {key} is unavailable."
    return BUILDERS[key].reason(document)


def pending_reason(document: Any) -> str:
    stage = document.skin.pending_topology
    reads = tuple(r for r in stage.inputs if r.output != "skin_deformation_settings")
    if not stage.asset or not reads:
        return ""
    try:
        current = revisions(document, {Port(r.owner, r.output) for r in reads})
        if set(current) == set(reads):
            return ""
    except (ValueError, KeyError):
        pass
    return "Inputs changed since retained topology was built; rebuild topology before retrying."


def operational(document: Any, resources: Any) -> dict[str, Eligibility]:
    skin = document.skin
    update = reference_reason(document, resources)
    warning = (
        ("Using accepted skin; construction settings have not been rebuilt.",)
        if skin.construction_stale
        else ()
    )
    fit = update or (skin.final.error if skin.final.status in ("failed", "invalid") else "")
    export = "" if skin.final.asset in resources.meshes else "Build final skin before exporting."
    return dict(
        update=allowed(update, warning),
        fit=allowed(fit, warning),
        export=allowed(export, export_warnings(skin)),
    )


def reference_reason(document: Any, resources: Any) -> str:
    try:
        return reference_compatibility(document, resources)
    except (KeyError, ValueError, TypeError):
        return "Skin reference data is incomplete or incompatible; rebuild the reference."


def reference_compatibility(document: Any, resources: Any) -> str:
    skin = document.skin
    reference = resources.skin.get(skin.reference)
    if reference is None or skin.final.asset not in resources.meshes:
        return "Build skin with a deformation reference first."
    if set(skin.reference_sources) - resources.meshes.keys():
        return "Retained anatomical material is missing; rebuild the skin reference."
    metadata = json.loads(reference.metadata)
    from .skin_assessment import compatible_sources

    if not compatible_sources(document, metadata):
        return "Skin contributors changed; rebuild the skin reference."
    if resources.meshes[skin.final.asset].mesh.counts[0] != len(reference.arrays["vertex_ids"]):
        return "Skin vertex identities changed; rebuild the skin reference."
    return source_failures(document, resources, metadata)


def source_failures(document: Any, resources: Any, metadata: Any) -> str:
    for row in metadata["sources"]:
        item = document.object(row["owner"])
        result = source_result(item, row["kind"], metadata["tissue_surface"])
        if result.status in ("failed", "invalid", "cancelled") or result.error:
            return str(item.name + ": " + (result.error or "The required surface is unavailable."))
        current = resources.meshes.get(result.asset or getattr(item, "asset", ""))
        if current is None:
            return str(item.name) + ": evaluate the required surface first."
    return ""


def source_result(item: Any, kind: str, policy: str) -> Any:
    if kind != "TISSUE":
        return item.result
    return item.rest_result if policy == "INFLATED_REST" else item.final_result


def export_warnings(skin: Any) -> tuple[str, ...]:
    if skin.construction_stale or skin.final.status != "ready" or skin.final.pending:
        return ("Skin has pending changes or unapplied settings; choose an export policy.",)
    return ()


class SkinStatusProvider:
    def __init__(self, session: Any):
        self.session = session
        self.key: Any = None
        self.value: Status | None = None
        self.pipeline_value: Any = None
        self.pipeline_configuration: Any = None
        self.listeners: list[Any] = []

    def subscribe(self, callback: Any) -> Any:
        self.listeners.append(callback)
        return lambda: self.listeners.remove(callback)

    def changed(self) -> None:
        self.refresh_key()
        for callback in tuple(self.listeners):
            callback()

    def refresh_key(self) -> bool:
        key = (
            skin_state_inputs.key(self.session.document),
            skin_state_inputs.resource_key(self.session.resources),
        )
        if self.key == key:
            return False
        self.key, self.value, self.pipeline_value = key, None, None
        return True

    def snapshot(self) -> Status:
        document, resources = self.session.document, self.session.resources
        self.refresh_key()
        if self.value is None:
            self.value = assess(document, resources)
        elif self.value.document_revision != document.revision:
            from dataclasses import replace

            self.value = replace(self.value, document_revision=document.revision)
        return self.value

    def pipeline_inputs(self, configuration: Any = None) -> Any:
        from . import skin_assessment
        from . import skin_builder_configuration as builders

        self.refresh_key()
        document = self.session.document
        configuration = configuration or builders.automatic(document.guiding_surface)
        if self.pipeline_value is None or self.pipeline_configuration != configuration:
            projected = builders.projected(document, configuration)
            self.pipeline_value = skin_assessment.assess(projected, self.session.resources)
            self.pipeline_configuration = configuration
        return self.pipeline_value

    def describe(self) -> dict[str, Any]:
        from .skin_pipeline_status import describe

        return asdict(self.snapshot()) | dict(pipeline=describe(self.session))

    def require(self, operation: str) -> None:
        status = self.snapshot().operations[operation]
        if not status.available:
            raise ValueError(status.reason)
