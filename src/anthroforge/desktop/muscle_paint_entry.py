"""Open Muscle Paint after the requested guide becomes safe to draw on."""

from anthroforge.application import guide_layers, guiding_surface


class PaintEntry:
    def __init__(self, tool):
        self.tool = tool
        self.clear()

    def clear(self):
        self.pending = None
        self.error = ""

    def state(self):
        return dict(pending=self.pending is not None, error=self.error)

    def context(self):
        session = self.tool.controller.session
        return session, session.scheduler.epoch, self.tool.signature()

    def prepare(self):
        session = self.tool.controller.session
        layer = session.document.guiding_surface.active
        if not layer:
            raise ValueError("Select a drawing checkpoint first.")
        job = guide_layers.pending_build(session, layer)
        if job:
            return self.await_build(job.id)
        layers = guiding_surface.states(session)["checkpoints"]
        index = session.document.guiding_surface.index(layer)
        missing = next((row for row in layers[:index + 1] if not row["current"]), None)
        if not missing:
            return True
        return self.request_update(session)

    def request_update(self, session):
        job = session.skin_pipeline.evaluate()
        if not job:
            raise ValueError(session.skin_pipeline.reason or "The drawing checkpoint is not ready.")
        return self.await_build(job)

    def await_build(self, job_id):
        self.pending = (self.context(), job_id) if job_id else None
        self.error = "" if job_id else self.tool.controller.message
        self.tool.changed.emit()
        return False

    def synchronize(self):
        if not self.pending:
            return
        context, key = self.pending
        if context != self.context():
            self.tool.dismissPaintEntry()
            return
        session = self.tool.controller.session
        job = session.scheduler.registry.by_id.get(key)
        if job and job.active:
            return
        if session.history.before is None and not session.waiting_save:
            self.complete(job)

    def complete(self, job):
        self.clear()
        if job and job.state == "succeeded":
            self.tool.begin("MUSCLE_PAINT")
        else:
            self.error = (job and job.error) or "Layer build stopped. Retry Muscle Paint."
        self.tool.changed.emit()
