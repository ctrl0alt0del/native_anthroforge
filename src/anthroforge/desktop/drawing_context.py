"""Capture displayed geometry once per stroke, never authored or staged replacements."""

from dataclasses import asdict
from math import isfinite, radians

from anthroforge.core.anatomical_surfaces import usable
from anthroforge.core.drawing import FitSettings, ProjectionSettings
from anthroforge.core.surface_references import SurfaceReference
from anthroforge.native import strokes


def capture(tool, normal):
    controller, options = tool.controller, tool.options
    handles, frames = surface_inputs(tool)
    plane = depth_plane(tool, normal)
    settings = ProjectionSettings(
        **{key: options[key] for key in ("depth", "first_plane", "offset", "relative")}
    )
    return strokes.Stroke(controller.session.engine, handles, frames, plane, settings.packed())


def surface_inputs(tool):
    controller, options = tool.controller, tool.options
    anatomy = zip(
        controller.snap_ids, controller.snap_handles, controller.snap_matrices, strict=True
    )
    if options["depth"] == "SURFACE" and options["selected_only"]:
        selected = set(controller.selection_view.selectedObjects)
        surfaces = [row for row in anatomy if row[0] in selected]
    else:
        surfaces = [*anatomy, *displayed_guides(controller)]
    tool.targets = tuple(target for target, _, _ in surfaces)
    handles = [handle for _, handle, _ in surfaces]
    tool.leases = tuple(controller.render_model.leases[int(key)] for key in handles)
    return handles, [frame for _, _, frame in surfaces]


def displayed_guides(controller):
    layers = controller.session.document.guiding_surface.layers
    accepted = {layer.id: layer.stage.asset for layer in layers if usable(layer.stage)}
    for row in controller.render_model.active_rows():
        layer = row.get("guide_layer")
        if not layer or not row["surface_visible"] or not row["handle"]:
            continue
        if accepted.get(layer) == row["geometry_asset"]:
            yield SurfaceReference(layer, "GUIDE_LAYER"), row["handle"], row["matrix"]


def placement(tool):
    return dict(targets=tool.targets, queries=tool.stroke.placements().tolist())


def depth_plane(tool, normal):
    controller = tool.controller
    if tool.options["depth"] != "IMAGE":
        return [*controller.session.workspace.cursor, *normal]
    selected = tool.options["image"] or controller.selection
    rows = controller.image_model.active_rows()
    row = next((r for r in rows if r["id"] == selected), None)
    if row is None:
        raise ValueError("Select a displayed reference image for image-plane drawing.")
    return strokes.plane(controller.session.engine, row["matrix"])


def point_records(samples):
    return [dict(position=row[:3], radius=row[3]) for row in samples]


def fit_settings(options):
    return asdict(
        FitSettings(
            method=options["method"],
            error=options["error"],
            closed=options["closed"],
            corner_angle=radians(options["corner_angle"]),
        )
    )


def substeps(options, mode):
    return mode == "DRAW" and options["depth"] == "SURFACE" and options["method"] != "POLYLINE"


def finish_settings(tool):
    settings = fit_settings(tool.options)
    measured = tool.stroke.settings(tool.options["error_pixels"])
    if tool.options["auto_close"]:
        settings["closed"] = settings["closed"] or measured["closed"]
    if tool.options["screen_error"] and measured["error"] > 0:
        settings["error"] = measured["error"]
    return settings


def validate_settings(options):
    ProjectionSettings(
        **{key: options[key] for key in ("depth", "first_plane", "offset", "relative")}
    )
    fit_settings(options)
    if not isfinite(options["radius"]) or options["radius"] < 0:
        raise ValueError("Drawing radius must be finite and nonnegative.")
    if not isfinite(options["error_pixels"]) or options["error_pixels"] <= 0:
        raise ValueError("Drawing pixel tolerance must be positive and finite.")
