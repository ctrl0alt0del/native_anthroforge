"""Isolate native evaluations and keep unaccepted results private until publication."""
from dataclasses import replace
from uuid import uuid4

from anthroforge.core import tissue_policy
from anthroforge.core.membranes import DirectMembrane
from anthroforge.core.mirroring import MirrorRule
from anthroforge.core.results import Port
from anthroforge.core.tissue_revisions import PHASES

from .. import dependencies, guide_paint, tissue_evaluation, tissue_operations, tissue_results
from .calibration import check


class Candidate:
    def __init__(self, engine, document, resources, recipes=None, recovered=()):
        self.engine, self.document = engine, document
        self.resources = resources.snapshot()
        self.assets = self.resources.meshes
        self.recipes = dict(recipes or {})
        self.recovered = list(recovered)

    def fork(self):
        return Candidate(self.engine, self.document, self.resources, self.recipes, self.recovered)

    def replace_document(self, **changes):
        self.document = replace(self.document, **changes)


def automatic(draft):
    if len(draft.result) != 1:
        openings = sum(len(row.region.rows)-1 for row in draft.result)
        raise ValueError(f"Found {len(draft.result)} footprints and {openings} openings. "
                         "Revise the guide or placement.")
    row, = draft.result
    if row.error or not row.preview:
        raise ValueError(row.error or "Repair the footprint.")
    return row.preview


def saved(session, target, key):
    source = session.document.object(key)
    row = session.document.guiding_surface.layer(target.checkpoint)
    if not isinstance(source, DirectMembrane) or row.stage.revision != target.revision:
        raise ValueError("Choose a current Direct Membrane on this checkpoint.")
    if source.support_layer != row.id or row.stage.asset != target.asset:
        raise ValueError("Choose an outline on the exact selected checkpoint.")
    if source.result.status != 'ready' or source.result.asset not in session.assets:
        raise ValueError("Rebuild the saved outline before using it.")
    if any(h.asset != target.asset for h in source.hits()):
        raise ValueError("The saved outline belongs to a different guide revision.")
    mesh = session.assets[source.result.asset].mesh
    return guide_paint.Preview(row.stage.asset, source, mesh)


def new_source(stage, preview, name, mirror):
    from ..mesh_fit import review

    surface = replace(preview.surface, id=str(uuid4()))
    draft = replace(preview, surface=surface)
    if mirror and not review.planes(stage.document, draft):
        raise ValueError("No mirror rule here. Turn off reflection to create one side.")
    source = guide_paint.install(stage, draft, name+" Membrane", "", True)
    if not mirror:
        stage.replace_document(mirror_rules=(*stage.document.mirror_rules, MirrorRule(source, inherit=False)))
    return stage.document.object(source)


def install(stage, preview, name, data, morphology, mirror=False):
    surface = new_source(stage, preview, name, mirror)
    item = tissue_operations.definition(surface, name, "MUSCLE")
    part, = item.parts
    part = replace(part, a=replace(part.a, inflation=data['law']))
    item = replace(item, parts=(part,), placement=data['placement'], neutral=data['neutral'],
                   morphology=morphology, both_sides=False)
    doc = stage.document
    tissue_policy.validate(item, doc.registry.records)
    guide = doc.guiding_surface.with_successor(surface.support_layer)
    stage.replace_document(objects=(*doc.objects, item), guiding_surface=guide)
    return item.id


def evaluate(stage, target, cancel, phases=PHASES):
    for phase in phases:
        check(cancel)
        doc = stage.document
        ports = dependencies.ports(doc, Port(target, phase))
        output = tissue_evaluation.evaluate(stage.engine, doc, stage.resources,
                                            target, phase, cancel.handle)
        tissue_results.publish(stage, doc, target, phase, output, ports)
    return stage.document.object(target)
