"""Small skin settings projection, separate from anatomy selection and computed payloads."""

from dataclasses import asdict

from PySide6.QtCore import Property, QObject, Signal, Slot

from anthroforge.application import (
    guide_batch_queries,
    guide_layer_edits,
    guide_pass_operations,
    guiding_surface,
    skin_builder_configuration,
    skin_pipeline_status,
    skin_reports,
)
from anthroforge.core import enclosure_parameters

from . import skin_contributor, skin_scene
from .chain_editor import ChainEditor
from .controller_actions import local_path
from .skin_export import SkinExport
from .skin_fit_panel import SkinFitPanel
from .values import qml


class SkinPanel(QObject):
    changed = Signal()

    def __init__(self, controller):
        super().__init__(controller)
        self.controller = controller
        self.current = None
        self.display = None
        self.values = {}
        self.fitting = SkinFitPanel(controller)
        self.exporting = SkinExport(controller)
        self.chain_editor = ChainEditor(controller)
        self.operations = controller.session.skin_status.snapshot().operations
        controller.changed.connect(self.refresh)
        controller.selectionChanged.connect(self.refresh)
        self.unsubscribe = controller.session.skin_status.subscribe(self.status_changed)
        self.refresh()

    def status_changed(self):
        operations = self.controller.session.skin_status.snapshot().operations
        if operations == self.operations:
            return
        self.operations = operations
        self.changed.emit()

    def refresh(self):
        session = self.controller.session
        skin, display = session.document.skin, context(self.controller, session)
        if skin is self.current and display == self.display:
            return
        self.current, self.display = skin, display
        self.values = authored(skin, session.document.guiding_surface) | dict(
            display=display[0], move=session.guide_move.status(),
            showDrawingLayer=skin_scene.visible(session, "scp_guide"), tissueLayer=tissue_layer(session, display[1]),
            guides=guide_status(session), unavailableMoves=unavailable_moves(session, display[1]),
            contributor=skin_contributor.describe(session, display[1]),
            reports=skin_reports.describe(session),
            pipeline=skin_pipeline_status.describe(session),
        )
        self.changed.emit()

    @Slot(str, result="QVariantMap")
    def batchOptions(self, member):
        return qml(guide_batch_queries.options(self.controller.session, member))

    @Slot(str, result="QVariantMap")
    def passOptions(self, member):
        return qml(guide_pass_operations.options(self.controller.session, member))

    @Slot(str)
    def importDraftPlan(self, path):
        self.controller.run("skin.draft.plan.import", {"path": local_path(path)})

    @Property(dict, notify=changed)
    def state(self):
        return qml(self.values)

    @Property(dict, notify=changed)
    def readiness(self):
        return qml(self.controller.session.skin_status.describe()["operations"])

    @Property(QObject, constant=True)
    def chains(self):
        return self.chain_editor

    @Property(QObject, constant=True)
    def fits(self):
        return self.fitting

    @Property(QObject, constant=True)
    def exporter(self):
        return self.exporting


def authored(skin, guide):
    data = asdict(skin) | {"draft_settings": asdict(guide.draft_settings)}
    data["configuration_state"] = configuration_state(guide, guide.layers[0].stage)
    if guide.draft_settings.backend == "AVBD":
        config = skin_builder_configuration.decode(guide)
        data["avbd_settings"] = asdict(config)
        data["parameters"] = enclosure_parameters.inspect(config)
    return data


def configuration_state(skin, envelope):
    applied = skin.applied_draft
    if applied is None:
        return "Saved draft provenance unknown" if envelope.asset else "No accepted draft yet"
    pending = skin.draft_settings.configuration() != applied.configuration
    return f"Applied: {applied.configuration.builder}" + (" · settings pending" if pending else "")


def guide_status(session):
    state = guiding_surface.states(session)
    passes = guide_pass_operations.list_passes(session, layer=state["checkpoints"][0])
    return state | dict(passes=passes, parents=guide_pass_operations.parents(session),
                        **guide_batch_queries.summary(session))


def tissue_layer(session, selected):
    from anthroforge.core import guide_support
    from anthroforge.core.tissues import TissueVCP

    item = session.document.registry.records.get(selected)
    return guide_support.support(session.document, item) if isinstance(item, TissueVCP) else ""


def unavailable_moves(session, selected):
    if not tissue_layer(session, selected):
        return []
    return sorted(guide_layer_edits.disappearing(session.document, selected))


def context(controller, session):
    selected = controller.selection
    item = session.document.registry.records.get(selected)
    return (
        session.workspace.skin_display,
        selected,
        id(item), session.workspace.show_scp_guide, session.workspace.show_vcp_guide,
        session.document.guiding_surface, id(getattr(session.guide_move, "repair", None)),
        id(session.document.index.entities), session.guide_move.phase, session.guide_move.job,
        tuple(skin_pipeline_status.describe(session).items()),
    )
