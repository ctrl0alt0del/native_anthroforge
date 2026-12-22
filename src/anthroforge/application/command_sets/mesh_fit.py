"""The desktop and scripting clients share session-only import commands."""

from ..command_contracts import direct, edit, method, query
from ..studio import search

COMMANDS = (
    direct("studio.suggest", search.suggest, journal=False),
    direct("guide.fill.preview", method("studio.support"), journal=False),
    edit("guide.fill.accept", method("studio.accept_fill"), isolated=True),
    direct("studio.run", method("studio.run"), journal=False),
    direct("studio.cancel", method("studio.cancel"), journal=False),
    direct("studio.close", method("studio.close"), journal=False),
    query("studio.status", method("studio.status")),
    edit("studio.create", method("studio.create"), isolated=True),
    direct("mesh_import.open", method("mesh_fit.load"), journal=False),
    direct("mesh_import.choose", method("mesh_fit.choose"), journal=False),
    direct("mesh_import.prepare", method("mesh_fit.prepare"), journal=False),
    direct("mesh_fit.recover", method("mesh_fit.recover"), journal=False),
    direct("mesh_fit.cancel", method("mesh_fit.cancel"), journal=False),
    query("mesh_fit.status", method("mesh_fit.status")),
    edit("mesh_fit.edit", method("mesh_fit.edit"), isolated=True),
    direct("mesh_footprint.preview", method("mesh_fit.preview"), journal=False),
    edit("mesh_footprint.approve", method("mesh_fit.approve"), isolated=True),
)
