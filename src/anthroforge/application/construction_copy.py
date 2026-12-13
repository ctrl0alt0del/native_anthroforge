"""Independent construction copies of SCPs, with one identity remapping."""

from dataclasses import replace
from typing import TYPE_CHECKING, cast
from uuid import uuid4

from anthroforge.core import graph_records
from anthroforge.core.construction import Curve, Primitive
from anthroforge.core.entities import SCP
from anthroforge.core.results import EvaluationResult, ReadRevision

from . import attachment_copies, junction_copies, shortcut_copies
from .curve_copy_resources import Copies

if TYPE_CHECKING:
    from .session import Session


def primitive(source: Primitive | None, mapping: dict[str, str]) -> Primitive | None:
    return cast(Primitive | None, graph_records.rewritten(source, mapping))


def entity(source: SCP, mapping: dict[str, str], parent: str) -> SCP:
    assert source.primitive is None or isinstance(source.primitive, Primitive)
    return replace(
        source,
        id=mapping[source.id],
        name=source.name + " copy",
        generation=0,
        parent=mapping.get(source.parent, parent),
        primitive=primitive(source.primitive, mapping),
        result=remap_result(source.result, mapping),
    )


def remap_inputs(
    inputs: tuple[ReadRevision, ...], mapping: dict[str, str]
) -> tuple[ReadRevision, ...]:
    return tuple(
        replace(
            value,
            owner=mapping.get(value.owner, value.owner),
            output=remap_output(value.output, mapping, value.owner),
            membership=tuple(sorted(mapping.get(key, key) for key in value.membership)),
        )
        for value in inputs
    )


def remap_output(output: str, mapping: dict[str, str], owner: str = "") -> str:
    from anthroforge.core.formula_dependencies import property_port, property_reference
    from anthroforge.core.results import Port

    if output.startswith("property:"):
        reference = property_reference(Port(owner, output))
        return property_port(shortcut_copies.reference(reference, mapping)).output
    if output.startswith("junction:"):
        return "junction:" + mapping.get(output[9:], output[9:])
    return output


def remap_result(result: EvaluationResult, mapping: dict[str, str]) -> EvaluationResult:
    return replace(
        result,
        inputs=remap_inputs(result.inputs, mapping),
        pending=tuple(mapping.get(key, key) for key in result.pending),
    )


def duplicate(session: "Session", ids: set[str], parent: str) -> dict[str, str]:
    mapping = {key: str(uuid4()) for key in ids}
    mapping = junction_copies.identities(session.document, mapping)
    copies = tuple(entity(e, mapping, parent) for e in session.document.entities if e.id in ids)
    junctions = session.document.junctions + junction_copies.records(session.document, mapping)
    session.replace_document(
        entities=(*session.document.entities, *attachment_copies.branch(session, copies, mapping)),
        objects=(*session.document.objects, *copied_curves(session, mapping)),
        guiding_surface=copy_passes(session.document.guiding_surface, mapping),
        junctions=junctions,
        **shortcut_copies.state(session.document, mapping),
    )
    return {key: mapping[key] for key in ids}


def copy_passes(guide, mapping):
    from anthroforge.core.guide_passes import remap

    added = remap(guide.combined_passes, mapping, lambda _: str(uuid4()))
    guide = replace(guide, combined_passes=(*guide.combined_passes, *added))
    return copy_batches(guide, mapping)


def copy_batches(guide, mapping):
    from anthroforge.core import guide_batch_copy as copies
    from . import guide_batch_operations as operations

    config = operations.config(guide)
    incoming = copies.incoming(config, mapping, only_batched=True)
    if not incoming:
        return guide
    batches = copies.merged(config, config, mapping)
    selected = replace(config, batches=batches, contributors=config.contributors + incoming)
    return operations.edit(guide, selected, guide.combined_passes)


def copied_curves(session: "Session", mapping: dict[str, str]) -> tuple[Curve, ...]:
    copies = Copies(session.resources, mapping)
    return tuple(
        copies.record(item)
        for item in session.document.objects
        if isinstance(item, Curve) and item.id in mapping
    )
