"""Anatomy operation declarations; common execution lives in command_execution."""

from .. import (
    graph_control_edits,
    graph_operations,
    joint_operations,
    mesh_replacement,
    operations,
    replacement_status,
)
from .. import primitive_operations as primitives
from ..command_contracts import direct, edit

COMMANDS = (
    edit("graph.controls.set", graph_control_edits.set_controls),
    edit("graph.update", graph_operations.update),
    edit("scp.empty", operations.empty),
    edit("scp.rename", operations.rename),
    edit("scp.color", operations.color),
    edit("scp.delete", operations.delete),
    edit("scp.duplicate", operations.duplicate),
    edit("scp.reparent", operations.reparent),
    edit("scp.wrap_root", operations.wrap_root),
    edit("scp.transform", operations.transform),
    edit("scp.attachment", operations.attachment),
    edit("scp.recapture", operations.recapture),
    edit("joint.pick", joint_operations.pick),
    edit("joint.reset", joint_operations.reset),
    edit("scp.origin", operations.move_origin),
    edit("attachments.enable", operations.toggle_attachments, project_scope=True),
    edit("scp.mesh.replace.apply", mesh_replacement.apply),
    direct("primitive.inspect", lambda session, **a: primitives.inspect(session, **a)),
    direct("scp.mesh.replace.assess", lambda session, **a: mesh_replacement.assess(session, **a)),
    direct("scp.mesh.replace.status", lambda session: mesh_replacement.status(session)),
    direct("scp.mesh.replace.cancel", lambda session: mesh_replacement.cancel(session)),
    direct(
        "scp.mesh.replace.eligibility",
        lambda session, target: replacement_status.describe(session, "mesh_replacement", target),
    ),
)
