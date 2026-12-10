"""Stage-specific estimates compose into one coordinated geometry job.

Initial coefficients are conservative heuristics in milliseconds, not latency guarantees.
Measured complete-job costs in ConstructionTaskScheduler can only increase the estimate.
"""

from typing import Any, Protocol

from anthroforge.core.scheduling import StageWorkload


class StagePolicy(Protocol):
    def estimate(self, workload: StageWorkload) -> float: ...


class PrimitiveStagePolicy:
    def estimate(self, workload: StageWorkload) -> float:
        return 0.1 + workload.points * 0.002 + workload.polygons * 0.004


class SurfaceStagePolicy:
    def estimate(self, workload: StageWorkload) -> float:
        return 0.2 + workload.points * 0.003 + workload.polygons * 0.004


POLICIES: dict[str, StagePolicy] = {
    "construction": PrimitiveStagePolicy(),
    "surface": SurfaceStagePolicy(),
}


def estimate(stages: tuple[StageWorkload, ...]) -> float:
    return sum(POLICIES[stage.kind].estimate(stage) for stage in stages)


def mesh_size(session: Any, item: Any) -> tuple[int, int]:
    """Points and faces of the SCP's stored source mesh."""
    dimensions = session.assets[item.primitive.source].mesh.counts
    return dimensions[0], dimensions[1]


def stages(session: Any, document: Any, entity: str) -> tuple[StageWorkload, ...]:
    """One construction stage: graph SCPs have no deformer, lattice or thickness stages."""
    points, faces = mesh_size(session, document.entity(entity))
    return (StageWorkload("construction", points, faces),)
