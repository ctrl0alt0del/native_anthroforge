"""Tissue anatomy records share mesh presentation without becoming Construction entries."""

from dataclasses import asdict

from anthroforge.application.object_frames import Frames
from anthroforge.core import tissue_policy, tissue_presets
from anthroforge.core.inflation_modes import DIRECT
from anthroforge.core.membranes import DirectMembrane
from anthroforge.core.tissue_parts import active
from anthroforge.core.tissues import TissueVCP

from .construction_projection import record as object_record
from .values import qml


def synchronize(projection, targets=None, frames=None):
    session = projection.controller.session
    tissues = {o.id: o for o in session.document.objects if isinstance(o, TissueVCP)}
    frames = frames or Frames(session.engine, session.document)
    for key in tissues:
        if targets is not None and key not in targets:
            continue
        item, frame = tissues[key], frames.world(key)
        cache = (item, frame, session.workspace, session.document.object(item.source))
        if projection.keys.get(key) != cache:
            projection.records[key] = record(session, item, frame)
            projection.keys[key] = cache
        if key not in projection.order:
            projection.order.append(key)


def record(session, item, frame):
    row = object_record(session, item, frame)
    row.update(metadata(item), geometryLabel=geometry_status(item))
    source = session.document.object(item.source)
    direct = isinstance(source, DirectMembrane)
    row.update(
        tissue_direct=direct,
        tissue_modes=list(DIRECT) if direct else sorted(tissue_policy.inflation_modes(source)),
        tissue_domain=tissue_policy.domain(source),
        tissue_presets=tissue_presets.available(source),
        tissue_masks=tissue_policy.region_masks(item),
    )
    return qml(row)


def geometry_status(item):
    result = item.result
    if result.status == "pending":
        return "Update pending · showing accepted geometry" if result.asset else "Update pending"
    if result.status == "unstacked":
        return "Stack update failed · showing intrinsic geometry"
    if result.status in ("failed", "blocked"):
        label = "Update blocked" if result.status == "blocked" else "Update failed"
        return label + (" · showing accepted geometry" if result.asset else "")
    if result.pending:
        return "Geometry ready · upstream update pending"
    return f"Geometry ready · revision {result.revision}" if result.asset else "Awaiting geometry"


def metadata(item):
    return dict(
        is_construction=False,
        is_tissue=True,
        depth=0,
        primitive=None,
        source=item.source,
        classification=item.classification,
        color=item.color,
        tissue_settings=settings(item),
    )


SCALARS = (
    "id",
    "source",
    "classification",
    "preset",
    "both_sides",
    "reverse",
    "resolution",
    "update_mode",
)


def settings(item):
    row = {name: getattr(item, name) for name in SCALARS}
    row["parts"] = [asdict(part) for part in active(item)]
    row["relaxation"] = asdict(item.relaxation)
    row["fields"] = [dict(name=f.name, domain=f.domain, count=len(f.values)) for f in item.fields]
    for name in ("constraints", "diagnostics"):
        row[name] = [asdict(value) for value in getattr(item, name)]
    return row

