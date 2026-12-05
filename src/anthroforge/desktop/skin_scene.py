"""Document skin uses existing staged mesh leases without an authored hierarchy node."""

from anthroforge.application.skin_fit_preview import displayed as fitted_preview
from anthroforge.core.entities import IDENTITY
from anthroforge.core.skin_sources import contributors

GUIDES = {"scp_guide": ("show_scp_guide", "#79b6bf"), "envelope": ("show_vcp_guide", "#cbb8a5")}


def primary(session):
    mode = session.workspace.skin_display
    if mode == "AUTO":
        return "envelope" if session.document.skin.update_mode == "DRAFT" else "final"
    return mode.lower()


def visible(session, name):
    if name in GUIDES:
        choice = getattr(session.workspace, GUIDES[name][0])
        if choice is not None:
            return choice
    return name == primary(session)


def stages(session, show_drawing_guide=False):
    seen = set()
    candidates = dict.fromkeys((primary(session), *GUIDES))
    if show_drawing_guide:
        candidates = {"scp_guide": None}
    for name in candidates:
        if name == "none" or not (show_drawing_guide or visible(session, name)):
            continue
        if name == "envelope" and not contributors(session.document):
            continue
        stage = stage_for(session.document, name)
        if stage.asset in session.assets and stage.asset not in seen:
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
    drawing_guide = controller.drawing_tools.uses_guide
    preview = None if drawing_guide else fitted_preview(session)
    result = [preview_row(session, preview)] if preview is not None else []
    for name, stage in stages(session, drawing_guide):
        if preview is not None and name not in GUIDES:
            continue
        row = record(session.document, stage, session.assets[stage.asset].mesh)
        if result or name in GUIDES and name != primary(session):
            row["id"] = name + ":" + str(session.document.id)
        if name in GUIDES:
            row["color"] = GUIDES[name][1]
        result.append(row)
    return result + paint_preview(session) + move_preview(session)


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
