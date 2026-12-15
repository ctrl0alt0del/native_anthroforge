"""The authoring plan interleaves tissue passes with complete skeletal operations."""

from dataclasses import dataclass
from enum import StrEnum
from typing import NewType

CheckpointInstanceId = NewType("CheckpointInstanceId", str)


class Construction(StrEnum):
    FOLLOW = "FOLLOW"
    REGION = "REGION"
    HULL = "HULL"
    BATCH = "BATCH"
    DISPLACEMENT = "DISPLACEMENT"


@dataclass(frozen=True, slots=True)
class GuidePass:
    members: tuple[str, ...]

    def __post_init__(self):
        if not self.members or len(set(self.members)) != len(self.members):
            raise ValueError("A guide pass requires distinct physical contributors.")


@dataclass(frozen=True, slots=True)
class GuideAction:
    key: str
    type: Construction
    payload: GuidePass
    support: CheckpointInstanceId | None = None

    def __post_init__(self):
        if not self.key or (self.type == Construction.DISPLACEMENT) != bool(self.support):
            raise ValueError("Only a tissue pass must name a concrete input checkpoint.")

    @property
    def physical_count(self):
        return 0 if self.support else len(self.payload.members)


@dataclass(frozen=True, slots=True)
class GuideConstructionPlan:
    actions: tuple[GuideAction, ...]

    def __post_init__(self):
        if len({a.key for a in self.actions}) != len(self.actions):
            raise ValueError("Repeated guide construction action.")
        if self.actions and self.actions[0].support:
            raise ValueError("A displacement needs an accepted skeletal seed.")
        supports = [a.support for a in self.actions if a.support]
        if len(supports) != len(set(supports)):
            raise ValueError("All peers on one instance must share a displacement pass.")
        for tissue in (True, False):
            keys = [k for a in self.actions if bool(a.support) == tissue for k in a.payload.members]
            if len(set(keys)) != len(keys):
                raise ValueError("Duplicate physical guide contributor.")


@dataclass(frozen=True, slots=True)
class GuideConstructionQueue:
    plan: GuideConstructionPlan
    cursor: int = 0
    physical: int = 0

    @property
    def next_action(self):
        return next(iter(self.plan.actions[self.cursor:self.cursor+1]), None)

    def accepted(self, key, members):
        action = self.next_action
        if not action or key != action.key or tuple(members) != action.payload.members:
            raise ValueError("Incomplete or out-of-order construction pass.")
        return GuideConstructionQueue(self.plan, self.cursor + 1,
            self.physical + action.physical_count)
