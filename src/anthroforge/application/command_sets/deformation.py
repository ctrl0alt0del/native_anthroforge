"""Hook operation declarations; common execution lives in command_execution."""

from .. import control_operations as controls
from .. import hook_operations as hooks
from ..command_contracts import direct, edit

COMMANDS = (
    edit("control.create", controls.create),
    edit("control.transform", controls.transform),
    edit("control.follow", controls.follow),
    edit("control.update", controls.update),
    edit("control.delete", controls.delete),
    edit("hook.create", hooks.create),
    edit("hook.link", hooks.link),
    edit("hook.unlink", hooks.unlink),
    edit("hook.weight", hooks.weight),
    edit("hook.update", hooks.update),
    edit("hook.rebind", hooks.rebind),
    edit("hook.follow", hooks.follow),
    direct("control.affected", lambda session, **a: controls.affected(session, **a)),
)
