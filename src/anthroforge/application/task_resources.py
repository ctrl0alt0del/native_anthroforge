"""Shared concurrency admission; estimates never terminate or reject isolated work."""

import os
from collections.abc import Callable, Iterable

from anthroforge.core.jobs import Job
from anthroforge.core.scheduling import ResourceDemand

from .worker_memory import available


def compute_capacity() -> int:
    """Leave one logical CPU of admission headroom for presentation and the OS."""
    return max(1, (os.cpu_count() or 1) - 1)


def default_workers() -> int:
    """Four native jobs scale on the measured host; avoid unbounded snapshot concurrency."""
    return min(4, compute_capacity())


def demand(job: Job) -> ResourceDemand:
    return job.assessment.schedule.resources if job.assessment else ResourceDemand()


def threads(row: ResourceDemand, capacity: int) -> int:
    return min(capacity, row.threads or capacity)


def computing(job: Job) -> bool:
    return job.future is not None and not job.future.done()


class Admission:
    def __init__(
        self,
        cpus: Callable[[], int | None] = compute_capacity,
        memory: Callable[[], int] = available,
    ) -> None:
        self.cpus, self.memory = cpus, memory

    def waiting(self, job: Job, active: Iterable[Job]) -> str:
        held = [other for other in active if other is not job and other.future is not None]
        if not held:
            return ""
        capacity = max(1, self.cpus() or 1)
        needed = demand(job)
        used = sum(threads(demand(other), capacity) for other in held if computing(other))
        if used + threads(needed, capacity) > capacity:
            return "Waiting for compute capacity"
        retained = sum(demand(other).memory_bytes for other in held)
        if retained + needed.memory_bytes > max(0, self.memory()):
            return "Waiting for estimated working memory"
        return ""
