"""Pure candidate computation. Production acceptance, contact solving and undo stay in AF."""

from dataclasses import dataclass
from enum import Enum

import igl
import numpy as np
from geometry import Review, clearance, dot, length, material, unit
from igl.copyleft import cgal


class Action(Enum):
    KEEP = "reuse"
    FOLLOW = "evaluate from capture"
    REBIND = "review lost correspondence"
    BUILD = "reconstruct affected sequence"
    DISCARD = "stale worker result"


@dataclass(frozen=True)
class Stamp:
    dependencies: tuple
    domains: tuple
    revisions: tuple
    parameters: tuple


def route(old, new):
    if old.dependencies != new.dependencies:
        return Action.BUILD
    if old.domains != new.domains:
        return Action.REBIND
    return Action.KEEP if old == new else Action.FOLLOW


def plan(nodes, old, new):
    """Topologically ordered. Missing upstream nodes here are external, already resolved."""
    result = {}
    future = set(nodes)
    for name in nodes:
        deps = new[name].dependencies
        if future.intersection(deps):
            raise Review("Cyclic or unordered dependencies")
        action = route(old[name], new[name]) if name in old else Action.BUILD
        upstream = [result[d] for d in deps if d in result]
        result[name] = propagate(action, upstream)
        future.remove(name)
    return result


def propagate(action, upstream):
    if Action.REBIND in upstream or action == Action.REBIND:
        return Action.REBIND
    if Action.BUILD in upstream or action == Action.BUILD:
        return Action.BUILD
    return Action.FOLLOW if Action.FOLLOW in upstream else action


def normals(p, faces):
    a, b, c = p[faces].transpose(1, 0, 2)
    vec = np.zeros_like(p)
    np.add.at(vec, faces, np.cross(b - a, c - a)[:, None])
    return unit(vec)


@dataclass(frozen=True)
class Field:
    rows: np.ndarray
    motion: np.ndarray

    def advances(self, n):
        ids = self.rows
        invalid = ids.size and (ids.min() < 0 or ids.max() >= len(n))
        if invalid or np.unique(ids).size != ids.size:
            raise Review("Invalid field row identities")
        advance = dot(self.motion, n[ids])
        if not np.isfinite(advance).all() or np.any(advance < -1e-8):
            raise Review("Invalid or inward proposal")
        return advance


@dataclass(frozen=True)
class Binding:
    rows: np.ndarray
    triangles: np.ndarray
    weights: np.ndarray

    def resolve(self, base, parent):
        hit = material(parent, self.triangles, self.weights)
        return Field(self.rows, hit - base[self.rows])


def height_field(rows, n, h):
    if not np.all(h >= 0):
        raise Review("Negative or undefined height")
    return Field(rows, n[rows] * h[:, None])


def propose(base, n, fields):
    """One simultaneous update for ordered peers, in canonical contributor order."""
    score = np.full(len(base), -np.inf)
    out = base.copy()
    for field in fields:
        ids, delta = field.rows, field.motion
        advance = field.advances(n)
        take = advance > score[ids]
        out[ids[take]] = base[ids[take]] + delta[take]
        score[ids[take]] = advance[take]
    return out


def screen(base, faces, out):
    """Endpoint screen relative to the current base. Does not prove containment or path safety."""
    if out.shape != base.shape or not np.isfinite(out).all():
        raise Review("Corrupt output")
    a, b, c = base[faces].transpose(1, 0, 2)
    x, y, z = out[faces].transpose(1, 0, 2)
    before, after = np.cross(b - a, c - a), np.cross(y - x, z - x)
    if np.any(dot(before, after) <= 0) or np.any(length(after) < 1e-9):
        raise Review("Turned or collapsed triangle")
    pairs = cgal.remesh_self_intersections(out, faces, detect_only=True, first_only=True)[2]
    if len(pairs):
        raise Review("Nonlocal self-intersection")


def sliding(witness, axis, vertices, allowed_faces, minimum):
    """Reproject to a declared opposing patch. Reject an off-patch or grazing witness."""
    _, ids, point = igl.point_mesh_squared_distance(witness, vertices, allowed_faces)
    a, b, c = vertices[allowed_faces[ids]].transpose(1, 0, 2)
    weights = igl.barycentric_coordinates(point, a, b, c)
    if np.any(weights.min(axis=1) < 1e-8):
        raise Review("Boundary witness requires disambiguation")
    if np.any(dot(unit(np.cross(b - a, c - a)), unit(axis)) >= 0):
        raise Review("Incorrect interface side")
    return clearance(witness, point, axis, minimum)


def passage(samples, vertices, faces, radius):
    """X. Clearance of a sampled polyline with a conservative spacing bound."""
    if radius <= 0 or len(samples) < 2:
        raise Review("Need a positive radius and two or more stations")
    d2, _, _ = igl.point_mesh_squared_distance(samples, vertices, faces)
    distance = np.sqrt(d2)
    intervals = length(np.diff(samples, axis=0))
    bound = np.minimum(distance[:-1], distance[1:]) - intervals / 2
    if not np.all(bound > radius):
        raise Review("Passage cannot be certified at this spacing")
    return bound.min()


def finish(base, faces, out, guards, expected, current):
    if current != expected:
        return Action.DISCARD
    screen(base, faces, out)
    for check in guards:
        check(out)
    return out
