"""Document skin uses existing staged mesh leases without an authored hierarchy node."""

from anthroforge.application.skin_fit_preview import displayed as fitted_preview
from anthroforge.core.entities import IDENTITY
from anthroforge.core.skin_sources import contributors

GUIDES = {"scp_guide": ("show_scp_guide", "#79b6bf"), "envelope": ("show_vcp_guide", "#cbb8a5")}


def shared_guide(session):
    guide = session.document.guiding_surface
    asset = guide.drawing.stage.asset
    return bool(asset) and asset == guide.layers[-1].stage.asset


def primary(session):
    mode = session.workspace.skin_display
    if mode != "AUTO":
        return mode.lower()
    document = session.document
    if document.skin.update_mode == "FINAL":
        return "final"
    if len(document.guiding_surface.layers) == 1 and not document.skin.final.asset:
        return "none"
    return "envelope"


def visible(session, name):
    if name not in GUIDES:
        return name == primary(session)
    workspace = session.workspace
    if shared_guide(session):
        # The eye owns the shared mesh. Older workspaces may only specify the draft flag.
        choice = workspace.show_scp_guide
        if choice is None:
            choice = workspace.show_vcp_guide
        return primary(session) in GUIDES if choice is None else choice
    choice = getattr(workspace, GUIDES[name][0])
    return name == primary(session) if choice is None else choice


def stages(session, show_drawing_guide=False):
    seen = set()
    candidates = dict.fromkeys((primary(session), *GUIDES))
    if show_drawing_guide:
        candidates = {"scp_guide": None}
    for name in candidates:
        if name == "none" or not (show_drawing_guide or visible(session, name)):
            continue
        stage = stage_for(session.document, name)
        if stage.asset not in session.assets or stage.asset in seen:
            continue
        if name in GUIDES and not contributors(session.document):
            continue
        seen.add(stage.asset)
        yield name, stage


def stage_for(document, name):
    if name == "scp_guide":
        return document.guiding_surface.drawing.stage
    return document.skin_stage(name)


def displayed(session):
    return next((stage for _, stage in stages(session)), None)


def rows(controller):
    session = controller.session
    if draft := controller.mesh_fit.editing_draft:
        return fit_support(session, draft)
    drawing_guide = controller.drawing_tools.uses_guide
    preview = None if drawing_guide else fitted_preview(session)
    result = [preview_row(session, preview)] if preview is not None else []
    for name, stage in stages(session, drawing_guide):
        if preview is not None and name not in GUIDES:
            continue
        row = guide_record(session, stage, name, drawing_guide, bool(result))
        result.append(row)
    return result + paint_preview(session) + move_preview(session)


def fit_support(session, draft):
    for step in session.document.guiding_surface.layers:
        if step.id == draft.target.checkpoint and step.stage.asset in session.assets:
            mesh = session.assets[step.stage.asset].mesh
            base = record(session.document, step.stage, mesh)
            return [base | dict(id="drawing-guide:" + step.id, color="#86a5ab")]
    return []


def guide_record(session, stage, name, drawing_guide, secondary):
    row = record(session.document, stage, session.assets[stage.asset].mesh)
    if drawing_guide and name == "scp_guide":
        row["id"] = "drawing-guide:" + str(session.document.id)
    elif secondary or name in GUIDES and name != primary(session):
        row["id"] = name + ":" + str(session.document.id)
    if name in GUIDES:
        row["color"] = GUIDES[name][1]
        row["membrane_parent"] = supports_membrane(session.document, stage.asset)
    return row


def supports_membrane(document, asset):
    parents = {step.id for step in document.guiding_surface.layers if step.stage.asset == asset}
    return any(getattr(item, "support_layer", None) in parents and getattr(item, "loops", ())
               for item in document.objects)


def move_preview(session):
    candidate = session.guide_move.preview or session.guide_move.working
    if candidate is None:
        return []
    context = candidate.context
    stage = context.document.guiding_surface.layer(candidate.destination).stage
    rows = [record(context.document, stage, context.assets[stage.asset].mesh) |
            dict(id="move-support:" + candidate.destination, color="#77b5c4", opacity=.55)]
    if session.guide_move.preview:
        rows.append(moved_tissue_row(session, context, candidate.target))
    return rows


def moved_tissue_row(session, context, target):
    from anthroforge.application.object_frames import Frames

    item = context.document.object(target)
    mesh = context.assets[item.final_result.asset].mesh
    frame = Frames(session.engine, context.document).world(target)
    return record(context.document, item.final_result, mesh) | dict(
        id="move-tissue:" + target, color="#d48568", matrix=list(frame)
    )


def paint_preview(session):
    paint = session.guide_paint.preview
    if paint is not None and paint.guide == session.document.guiding_surface.drawing.stage.asset:
        row = preview_row(session, paint) | dict(
            id="guide-paint:" + str(session.document.id),
            geometry_asset=session.guide_paint.job, color="#ffb34d"
        )
        return [row]
    return []


def preview_row(session, candidate):
    return dict(
        id="skin:" + str(session.document.id),
        handle=candidate.mesh.handle,
        chunks=candidate.mesh.counts[4],
        geometry_asset=session.skin_fit_preview.token,
        geometry_revision=0,
        asset="",
        **placement(),
        **style(),
    )


def record(document, stage, mesh):
    return dict(
        id="skin:" + str(document.id),
        handle=mesh.handle,
        chunks=mesh.counts[4],
        geometry_asset=stage.asset,
        geometry_revision=stage.revision,
        asset=stage.asset,
        **placement(),
        **style(),
    )


def placement():
    return dict(
        matrix=list(IDENTITY),
        geometry_offset=[0, 0, 0],
        trs=[0, 0, 0, 0, 0, 0, 1, 1, 1],
        quaternion=[1, 0, 0, 0],
    )


def style():
    return dict(
        visible=True,
        pickable=False,
        readonly=True,
        anchors=[],
        opacity=1.0,
        color="#cbb8a5",
        surface_visible=True,
        surface_pickable=False,
        context_dimmed=False,
    )
