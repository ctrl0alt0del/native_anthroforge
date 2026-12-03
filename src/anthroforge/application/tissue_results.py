"""Stage publications own provenance and distinguish intrinsic display from final readiness."""

from dataclasses import replace
from typing import Any
from uuid import uuid4

from anthroforge.core.results import Port
from anthroforge.core.tissue_revisions import PHASES
from anthroforge.core.tissues import TissueVCP

from . import dependencies
from .assets import Asset
from .evaluation_results import accepted_result
from .tissue_materials import accepted as accepted_material
from .tissue_output import TissueOutput


def install(session: Any, item: TissueVCP) -> None:
    session.replace_document(
        objects=tuple(item if o.id == item.id else o for o in session.document.objects)
    )


def publish(
    session: Any, document: Any, target: str, phase: str, output: TissueOutput, ports: Any
) -> None:
    current = session.document.object(target)
    key = register(session, output, phase)
    result = accept(document, current, phase, ports, key, output)
    install(session, replace(current, **publication(current, phase, result, output)))


def publication(
    current: TissueVCP, phase: str, result: Any, output: TissueOutput
) -> dict[str, Any]:
    changes: dict[str, Any] = {phase + "_result": result}
    if output.base is not None:
        changes["base_state"] = output.base
    changes.update(material_changes(output, phase, result.asset))
    if output.diagnostics is not None:
        changes["diagnostics"] = (
            *[d for d in current.diagnostics if d.stage != phase],
            *output.diagnostics,
        )
    if phase in ("intrinsic", "final"):
        changes["result"] = replace(result, status="unstacked" if phase == "intrinsic" else "ready")
    return changes


def material_changes(output: TissueOutput, phase: str, asset: str) -> dict[str, Any]:
    if output.material is None:
        return {}
    return {phase + "_material": accepted_material(output.material, phase, asset)}


def accept(
    document: Any, item: TissueVCP, phase: str, ports: Any, key: str, output: TissueOutput
) -> Any:
    before = replace(
        item,
        result=getattr(item, phase + "_result"),
        construction_revision=getattr(item, phase + "_revision"),
    )
    required = dependencies.ports(document, Port(item.id, phase))
    result = accepted_result(document, before, ports, key, required)
    return replace(result, revision=content_revision(item, phase, key, output))


def content_revision(item: TissueVCP, phase: str, key: str, output: TissueOutput) -> int:
    previous = getattr(item, phase + "_result")
    same = phase == "final" and key == previous.asset
    return (
        int(previous.revision)
        if same and previous.revision and not previous.error
        else int(previous.revision) + 1
    )


def register(session: Any, output: TissueOutput, phase: str) -> str:
    return register_meshes(session.assets, output, phase)


def register_meshes(meshes: Any, output: TissueOutput, phase: str) -> str:
    if output.chart is not None and output.base is not None:
        meshes[output.base.chart] = Asset(output.chart, "guided tissue chart", "", 1.0, False)
    if output.mesh is None:
        return output.asset
    key = str(uuid4())
    meshes[key] = Asset(output.mesh, "generated tissue " + phase, "", 1.0, False)
    return key


def fail(session: Any, target: str, phase: str, error: str) -> None:
    from anthroforge.core.results import Port

    from .output_tasks import propagate

    item = session.document.registry.authored.get(target)
    if not isinstance(item, TissueVCP):
        return
    previous = getattr(item, phase + "_result")
    if previous.status == "failed" and previous.error == error:
        return
    install(session, failed(item, phase, error))
    propagate(session, {Port(target, phase)})


def failed(item: TissueVCP, phase: str, error: str) -> TissueVCP:
    result = replace(getattr(item, phase + "_result"), status="failed", error=error)
    fallback = (
        phase == "final"
        and bool(item.intrinsic_result.asset)
        and item.intrinsic_result.status == "ready"
    )
    source = item.intrinsic_result if fallback else item.result
    display = replace(source, status="unstacked" if fallback else "failed", error=error)
    return replace(item, **{phase + "_result": result, "result": display})


def pending(item: TissueVCP, phases: set[str]) -> TissueVCP:
    changes = {
        phase + "_result": replace(getattr(item, phase + "_result"), status="pending")
        for phase in PHASES
        if phase in phases
    }
    return replace(item, result=replace(item.result, status="pending"), **changes)


def mark_pending(session: Any, ports: Any) -> None:
    if any(not row.target for row in session.document.external_references):
        from .assembly_result_state import blocked

        ports = ports - blocked(session.document)
    phases: dict[str, set[str]] = {}
    for port in ports:
        if port.output in PHASES:
            phases.setdefault(port.owner, set()).add(port.output)
    objects = tuple(
        pending(o, phases[o.id]) if isinstance(o, TissueVCP) and o.id in phases else o
        for o in session.document.objects
    )
    if objects != session.document.objects:
        session.replace_document(objects=objects)
