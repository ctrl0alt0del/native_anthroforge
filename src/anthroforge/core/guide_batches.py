"""Authored layer-zero batches. A contour is resolved from geometry at build time."""

from dataclasses import dataclass, field, replace
from math import isfinite

from . import guide_chains

PRESETS = {"General": (3.0, 0.12, 4.2, 5.9), "Hands": (1.6, 0.13, 7.5, 4.6),
           "Feet": (2.1, 0.09, 7.5, 4.6)}


def positive(value):
    return type(value) in (float, int) and isfinite(value) and value > 0


@dataclass(frozen=True, slots=True)
class Surface:
    pitch: float = 3.0
    level: float = 0.12
    density: float = 4.2
    edge: float = 5.9
    sigma: float = 0.9
    radius: float = 2.3
    iterations: int = 10
    relaxation: float = 0.18

    def __post_init__(self):
        values = self.pitch, self.level, self.density, self.edge, self.sigma, self.radius
        if not all(map(positive, values)) or self.level >= 1:
            raise ValueError("Use positive finite values and a contour level strictly between 0 and 1.")
        if type(self.iterations) is not int or not 0 <= self.iterations <= 2147483647:
            raise ValueError("Mesh smoothing iterations must be a nonnegative integer.")
        if type(self.relaxation) not in (float, int) or not 0 <= self.relaxation <= 1:
            raise ValueError("Relaxation must be between 0 and 1.")


def preset(name):
    if name not in PRESETS:
        raise ValueError("Unknown guide mesh preset.")
    return Surface(*PRESETS[name])


def names(*values):
    if not all(isinstance(v, str) and v.strip() for v in values):
        raise ValueError("Guide names and identities must be nonempty.")


def unique_labels(rows, kind):
    seen = set()
    for row in rows:
        if row.label in seen:
            raise ValueError(f'{kind} "{row.label}" already exists. Choose another name.')
        seen.add(row.label)


def unique(values):
    if len(values) != len(set(values)):
        raise ValueError("Duplicate guide identity or overlapping membership.")


@dataclass(frozen=True, slots=True)
class HullPass:
    id: str
    label: str
    members: tuple[str, ...] = ()
    separate: bool = False
    parent: str = ""

    def __post_init__(self):
        names(self.id, self.label, *self.members)
        unique(self.members)
        if type(self.separate) is not bool or not isinstance(self.parent, str):
            raise ValueError("Invalid combined hull settings.")


@dataclass(frozen=True, slots=True)
class Assignment:
    hull: str
    instance: str
    group: str

    def __post_init__(self):
        names(self.hull, self.group)
        if self.group in ("Automatic", "New group…"):
            raise ValueError("Choose a distinct remeshing group name.")
        if not isinstance(self.instance, str):
            raise ValueError("Expected a mirror rule identity.")


@dataclass(frozen=True, slots=True)
class Batch:
    id: str
    label: str
    members: tuple[str, ...] = ()
    passes: tuple[HullPass, ...] = ()
    groups: tuple[Assignment, ...] = ()
    preset: str = "General"
    surface: Surface = field(default_factory=Surface)
    chains: tuple[guide_chains.Chain, ...] = ()

    def __post_init__(self):
        names(self.id, self.label, *self.members)
        unique(self.members)
        unique_labels(self.passes, "Pass")
        unique([p.id for p in self.passes] + list(self.members))
        unique([k for p in self.passes for k in p.members])
        unique([(r.hull, r.instance) for r in self.groups])
        if self.preset not in PRESETS or not isinstance(self.surface, Surface):
            raise ValueError("Invalid batch surface settings.")
        if self.memberships.keys() - set(self.members):
            raise ValueError("A combined pass must stay within its batch.")
        self.validate_groups()

    def validate_groups(self):
        singles = set(self.members) - self.memberships.keys()
        guide_chains.validate(self.chains, singles)
        passes = {p.id: p for p in self.passes}
        for r in self.groups:
            if r.hull in singles:
                continue
            p = passes.get(r.hull)
            if not p or (r.instance and not p.separate):
                raise ValueError("Invalid remeshing assignment for this hull.")

    @property
    def memberships(self):
        return {k: p for p in self.passes for k in p.members}

    def group(self, hull, instance):
        return next((r.group for r in self.groups if (r.hull, r.instance) == (hull, instance)), "")


def decode(record):
    data = dict(record)
    data["members"] = tuple(data.get("members", ()))
    data["passes"] = tuple(decode_pass(p) for p in data.get("passes", ()))
    data["groups"] = tuple(Assignment(**r) for r in data.get("groups", ()))
    data["chains"] = tuple(guide_chains.decode(r) for r in data.get("chains", ()))
    data["surface"] = Surface(**data["surface"]) if "surface" in data else preset(data.get("preset", "General"))
    return Batch(**data)


def decode_pass(record):
    return HullPass(**(record | dict(members=tuple(record.get("members", ())))))


def membership(batches):
    return {key: b for b in batches for key in b.members}


def validate(batches):
    unique([b.id for b in batches] + [p.id for b in batches for p in b.passes])
    unique([key for b in batches for key in b.members])
    unique_labels(batches, "Batch")


def without(batch, removed, moved=()):
    members = tuple(k for k in batch.members if k not in removed)
    passes = tuple(replace(p, members=tuple(k for k in p.members if k in members))
                   for p in batch.passes if p.id not in moved)
    dropped = set(removed) | set(moved) | {p.id for p in passes if not p.members}
    return replace(batch, members=members, passes=passes,
                   chains=guide_chains.remaining(batch.chains, set(removed)),
                   groups=tuple(r for r in batch.groups if r.hull not in dropped))
