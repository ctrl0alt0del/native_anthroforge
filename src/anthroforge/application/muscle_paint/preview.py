"""One running read-only stroke prefix and one coalesced replacement per gesture."""
from functools import partial

from anthroforge.core.jobs import TERMINAL, Job
from anthroforge.core.scheduling import Workload
from anthroforge.native.mesh import NativeCancellation

from . import jobs


class Preview:
    def __init__(self, service):
        self.service = service
        self.gesture = self.sequence = self.accepted = 0
        self.state = self.queued = self.ribbon = None
        self.job = ""

    def clear(self, retain=False):
        self.gesture += 1
        self.state = self.queued = None
        if self.running():
            scheduler = self.service.session.scheduler
            scheduler.cancel_job(self.job, obsolete=True, reason="newer_request")
        self.job = ""
        if not retain:
            self.ribbon = None

    def start(self):
        self.clear()
        self.state = jobs.stamp(self.service)

    def request(self, arguments):
        if self.state is None:
            return
        self.sequence += 1
        self.queued = arguments
        self.pump()

    def running(self):
        task = self.service.session.scheduler.registry.by_id.get(self.job)
        return task and task.state not in TERMINAL

    def pump(self):
        if self.state is None:
            if not self.service.pending():
                self.ribbon = None
            return
        if not self.service.active or jobs.stamp(self.service) != self.state:
            return self.clear()
        if self.queued and not self.running():
            arguments, self.queued = self.queued, None
            self.submit(arguments)

    def submit(self, arguments):
        session = self.service.session
        prepare = partial(jobs.capture, self.service, self.state)
        worker = jobs.stroke_worker(self.service, arguments, preview=True)
        install = partial(self.install, self.gesture, self.sequence)
        task = Job("Preview muscle stroke", frozenset(), prepare, worker, install,
                   kind="guide_paint", writes=False, user_cancelable=False)
        task.cancel = NativeCancellation(session.engine)
        task.workload = lambda _: Workload(candidates=sum(map(len, arguments[0])))
        self.job = task.id
        session.scheduler.submit(task)

    def install(self, gesture, sequence, draft):
        if gesture != self.gesture or sequence <= self.accepted or self.state is None:
            return
        jobs.verify(self.service, self.state)
        if draft is self.service.current() or (draft.ribbon and draft.ribbon.parts):
            self.ribbon = draft.ribbon
            self.accepted = sequence
