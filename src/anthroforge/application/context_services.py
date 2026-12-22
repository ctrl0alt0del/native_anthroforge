"""Explicit application composition shared by root and variant editing contexts."""

from typing import Any

from . import preparation_lifecycle, preview_lifecycle, shortcut_lifecycle
from .issues import lifecycle as issue_lifecycle
from .mesh_fit import service as mesh_fit
from .muscle_paint import service as muscle_paint
from .service_lifecycle import Lifecycle
from .skin_pipeline import attach as attach_skin_pipeline
from .skin_status import attach as attach_skin_status
from .studio.service import attach as attach_studio


def attach(session: Any) -> None:
    session.services = Lifecycle()
    for factory in (
        preparation_lifecycle.attach,
        muscle_paint.attach,
        mesh_fit.attach,
        attach_studio,
        issue_lifecycle.attach,
        shortcut_lifecycle.attach,
        attach_skin_status,
        attach_skin_pipeline,
        preview_lifecycle.attach,
    ):
        session.services.register(factory(session))
