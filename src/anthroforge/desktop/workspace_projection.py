"""Camera and skin overlays publish separately from anatomy and construction rows."""

from dataclasses import fields

from anthroforge.core.entities import Workspace

SEPARATE_FIELDS = {"camera", "orthographic", "skin_display", "show_scp_guide", "show_vcp_guide"}
SCENE_FIELDS = tuple(f.name for f in fields(Workspace) if f.name not in SEPARATE_FIELDS)


def scene_key(workspace):
    return tuple(getattr(workspace, name) for name in SCENE_FIELDS) if workspace else None
