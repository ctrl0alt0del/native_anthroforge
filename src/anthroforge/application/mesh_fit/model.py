"""All distances are in metres. Geometry is immutable and shared across undo entries."""

from dataclasses import dataclass
from typing import Any

import numpy as np


def frozen(values):
    data = np.array(values, copy=True, order="C")
    data.setflags(write=False)
    return data


@dataclass(frozen=True, eq=False)
class Surface:
    v: np.ndarray
    f: np.ndarray

    @classmethod
    def read(cls, mesh):
        return cls(frozen(mesh.array(0)), frozen(mesh.array(3).astype(np.int64)))


@dataclass(frozen=True, eq=False)
class Source:
    name: str
    full: Surface
    labels: np.ndarray
    counts: tuple[int, ...]
    removed: int


@dataclass(frozen=True, eq=False)
class Rig:
    surface: Surface
    nodes: np.ndarray
    lines: tuple
    gaps: np.ndarray
    weights: np.ndarray
    filled: int


@dataclass(frozen=True, eq=False)
class Pose:
    anchor: np.ndarray
    origin: np.ndarray
    normal: np.ndarray
    rotation: np.ndarray
    scale: float = 1.0
    docked: np.ndarray | None = None


@dataclass(frozen=True)
class Mark:
    kind: str
    point: tuple
    radius: float
    axis: tuple = ()


@dataclass(frozen=True)
class Target:
    checkpoint: str
    asset: str
    revision: int
    construction: tuple = ()


@dataclass(frozen=True, eq=False)
class Draft:
    id: str
    name: str
    target: Target
    source: Source
    parts: tuple[int, ...] = (0,)
    rig: Rig | None = None
    pose: Pose | None = None
    visible: bool = True
    level: str = "Balanced"
    marks: tuple = ()
    disabled: tuple = ()
    mirror: bool = False
    review: str = ""
    result: tuple[Any, ...] = ()
    selected: tuple[int, ...] = ()
    contacts: tuple = ()
    repair: bool = False
