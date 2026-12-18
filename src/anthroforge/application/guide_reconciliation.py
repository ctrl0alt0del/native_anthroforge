"""Resolve the request against the applied configuration before admitting any guide work."""

import json
from dataclasses import replace

from anthroforge.core.guide_reconciliation import Facts, decide


def configure(session, mode):
    guide = session.document.guiding_surface
    if mode != guide.reconciliation:
        session.replace_document(guiding_surface=replace(guide, reconciliation=mode))


def compatible(document, resources):
    from .guide_attachment_transport import operation

    guide = document.guiding_surface
    for row in guide.layers:
        if row.enclosure:
            asset = resources.skin.get(row.stage.attachment)
            if not asset or row.stage.data not in resources.skin:
                return False
            version = json.loads(asset.metadata).get("rigidrbf")
            if version != (1 if row.rigidrbf else None):
                return False
    return operation(document, resources) == "transport"


def route(doc, resources, target="", fitting=False):
    guide = doc.guiding_surface
    if target and not guide.layer(target).enclosure:
        raise ValueError("Full rebuild needs a skeletal checkpoint.")
    built = guide.previously_built or any(r.stage.asset for r in guide.layers)
    valid = bool(built and not target and compatible(doc, resources))
    return decide(Facts(guide.reconciliation, bool(built), valid, guide.layers[0].rigidrbf,
                        target=target, fitting=fitting))


def transport_method(request, asset):
    guide = request.document.guiding_surface
    info = json.loads(asset.metadata)
    migrated = info.get("rigidrbf") == 1
    fit = bool(request.transport and request.transport.fit_only)
    choice = decide(Facts(guide.reconciliation, True, True, migrated, fitting=fit))
    if choice.reason:
        raise ValueError(choice.reason)
    return choice.operation


def description(row):
    if not row.enclosure:
        return dict(reference="", route="Displacement")
    reference = "RigidRBF" if row.rigidrbf else "Legacy"
    route = reference if row.transported else "Built"
    if not row.stage.asset:
        return dict(reference="", route="")
    return dict(reference=reference, route=route)


def needs_full(guide, row):
    return guide.reconciliation == "FULL" and row.enclosure and row.transported
